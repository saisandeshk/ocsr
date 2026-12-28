import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
worth, expected_sarsa = mod.worth, mod.expected_sarsa


def pick(Q, s, eps, rng):
    if rng.random() < eps:
        return int(rng.integers(Q.shape[1]))
    return int(Q[s].argmax())


def test_the_worth_by_hand():
    # 0.8 * 6 + 0.2 * (1 + 6 + 2 + 3) / 4
    assert worth(np.array([1.0, 6.0, 2.0, 3.0]), 0.2) == pytest.approx(5.4)
    assert isinstance(worth(np.array([1.0, 2.0]), 0.5), float)


def test_no_dice_is_the_best_and_only_dice_the_mean():
    row = np.array([-3.0, 5.0, 1.0])
    assert worth(row, 0.0) == 5.0 and worth(row, 1.0) == pytest.approx(1.0)


def test_it_is_the_mean_of_what_a_player_draws():
    Q, rng = np.array([[2.0, -1.0, 7.0, 7.0, 0.0]]), np.random.default_rng(0)
    drawn = np.mean([Q[0, pick(Q, 0, 0.4, rng)] for _ in range(40_000)])
    assert worth(Q[0], 0.4) == pytest.approx(drawn, abs=0.05)


def test_one_long_run_step_by_step():
    def play(s, a, rng):
        t = (s + a + 1) % 4
        return t, float(rng.normal()) + a, bool(rng.random() < 0.2)

    got = expected_sarsa(play, 2, 4, 3, 40, 0.3, 0.9, 0.25, np.random.default_rng(5))
    want, rng = np.zeros((4, 3)), np.random.default_rng(5)
    for _ in range(40):
        s, done = 2, False
        while not done:
            a = pick(want, s, 0.25, rng)
            t, r, done = play(s, a, rng)
            later = 0.0 if done else 0.75 * max(want[t]) + 0.25 * sum(want[t]) / 3
            want[s, a] += 0.3 * (r + 0.9 * later - want[s, a])
            s = t
    np.testing.assert_allclose(got, want)


def test_without_dice_it_is_q_learning():
    def play(s, a, rng):
        t = s + (1 if a else -1)
        return t, {0: 1.0, 4: 10.0}.get(t, 0.0), t in (0, 4)

    Q = expected_sarsa(play, 2, 5, 2, 1, 0.5, 0.5, 0.0, np.random.default_rng(0))
    # Zeros everywhere: it takes the first action, left, twice.
    np.testing.assert_allclose(Q[1:3, 0], [0.5, 0.0])


def test_full_steps_do_no_harm_in_a_world_without_chance():
    def play(s, a, rng):
        t = s + (1 if a else -1)
        return t, {0: 0.0, 5: 1.0}.get(t, -0.1), t in (0, 5)

    Q = expected_sarsa(play, 1, 6, 2, 400, 1.0, 1.0, 0.2, np.random.default_rng(1))
    # The values solve their own equations exactly, for the player who errs with 0.2.
    V = 0.8 * Q[1:5].max(axis=1) + 0.2 * Q[1:5].mean(axis=1)
    np.testing.assert_allclose(Q[1:4, 1], -0.1 + V[1:], atol=1e-9)
    np.testing.assert_allclose(Q[2:5, 0], -0.1 + V[:-1], atol=1e-9)
    assert Q[4, 1] == 1.0 and Q[1, 0] == 0.0


def test_the_row_stays_as_it_was():
    row = np.array([1.0, 2.0, 0.0])
    worth(row, 0.3)
    np.testing.assert_array_equal(row, [1, 2, 0])
