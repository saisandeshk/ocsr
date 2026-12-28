import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
step, learn = mod.step, mod.learn


def softmax(x):
    p = np.exp(x - np.max(x))
    return p / p.sum()


def draw(scores, rng):
    return int(
        np.searchsorted(np.cumsum(softmax(scores))[:-1], rng.random(), side="right")
    )


def test_one_step_by_hand():
    theta, V = np.array([[0.0, 0.0], [0.0, 0.0]]), np.array([1.0, 4.0])
    # 0.5 + 0.5 * 4 - 1 = 1.5. Both actions had the probability 1/2.
    surprise = step(
        theta, V, 0, 1, 0.5, 1, False, lr_actor=0.4, lr_critic=0.2, gamma=0.5
    )
    assert surprise == pytest.approx(1.5) and type(surprise) is float
    np.testing.assert_allclose(V, [1.3, 4])
    np.testing.assert_allclose(theta, [[-0.3, 0.3], [0, 0]])


def test_the_probabilities_of_all_actions_count():
    theta, V = np.log(np.array([[1.0, 2.0, 5.0]])), np.zeros(1)
    before = theta.copy()
    step(theta, V, 0, 2, -1.0, 0, True, lr_actor=1.0, lr_critic=0.0, gamma=0.9)
    np.testing.assert_allclose(theta - before, [[1 / 8, 2 / 8, -3 / 8]])
    np.testing.assert_array_equal(V, [0])


def test_after_the_last_step_nothing_is_worth_anything():
    theta, V = np.zeros((2, 2)), np.array([2.0, 100.0])
    assert step(theta, V, 0, 0, 3.0, 1, True, 0.1, 0.5, 0.9) == pytest.approx(1.0)
    np.testing.assert_allclose(V, [2.5, 100])


def test_a_step_that_stays_uses_the_old_value_twice():
    theta, V = np.zeros((1, 2)), np.array([10.0])
    assert step(theta, V, 0, 0, 0.0, 0, False, 0.2, 0.5, 0.5) == pytest.approx(-5.0)
    np.testing.assert_allclose(V, [7.5])
    np.testing.assert_allclose(theta, [[-0.5, 0.5]])


def test_the_actor_goes_along_the_gradient_of_the_log_probability():
    rng = np.random.default_rng(0)
    theta, V = rng.normal(size=(1, 4)), np.zeros(1)
    old, a, h = theta.copy(), 2, 1e-6
    slope = np.array(
        [
            (np.log(softmax(old[0] + h * e)[a]) - np.log(softmax(old[0] - h * e)[a]))
            / (2 * h)
            for e in np.eye(4)
        ]
    )
    step(theta, V, 0, a, 1.7, 0, True, 0.3, 0.1, 0.9)
    np.testing.assert_allclose(theta[0] - old[0], 0.3 * 1.7 * slope, atol=1e-8)


def test_one_long_run_step_by_step():
    def play(s, a, rng):
        return (s + a + 1) % 3, float(rng.normal()) - a, bool(rng.random() < 0.3)

    theta, V, steps = learn(play, 1, 3, 3, 30, 0.2, 0.3, 0.9, np.random.default_rng(4))
    want, worth, count, rng = (
        np.zeros((3, 3)),
        np.zeros(3),
        [],
        np.random.default_rng(4),
    )
    for _ in range(30):
        s, done, n = 1, False, 0
        while not done:
            a = draw(want[s], rng)
            t, r, done = play(s, a, rng)
            d = r + (0 if done else 0.9 * worth[t]) - worth[s]
            want[s] = want[s] + 0.2 * d * (np.eye(3)[a] - softmax(want[s]))
            worth[s] += 0.3 * d
            s, n = t, n + 1
        count.append(n)
    np.testing.assert_allclose(theta, want)
    np.testing.assert_allclose(V, worth)
    assert list(steps) == count


def corridor(s, a, rng):
    go = 1 if a == 1 else -1
    t = max(0, s + (go if rng.random() < 0.8 else -go))
    return t, 1.0 if t == 5 else -0.02, t == 5


def test_with_a_critic_the_whole_corridor_is_learned():
    theta, V, steps = learn(
        corridor, 0, 6, 2, 400, 0.2, 0.1, 0.95, np.random.default_rng(1)
    )
    assert all(softmax(row)[1] > 0.8 for row in theta[:5])
    assert np.all(np.diff(V[:5]) > 0) and np.mean(steps[-50:]) < 12


def test_without_a_critic_only_the_last_square_is_learned():
    theta, V, _ = learn(
        corridor, 0, 6, 2, 400, 0.2, 0.0, 0.95, np.random.default_rng(1)
    )
    np.testing.assert_array_equal(V, np.zeros(6))
    assert softmax(theta[4])[1] > 0.9 and all(
        softmax(row)[1] < 0.75 for row in theta[:4]
    )
