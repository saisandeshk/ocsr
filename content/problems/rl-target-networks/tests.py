import numpy as np

from _load import load_solution

mod = load_solution(__file__)
follow, learn = mod.follow, mod.learn

X = np.array([[1.0, 1.0], [3.0, 2.0]])
NEXT = np.array([[3.0, 2.0], [3.0, 2.0]])


def test_a_soft_step_by_hand():
    frozen, net = (
        [np.array([0.0, 10.0]), np.array([[4.0]])],
        [np.array([10.0, 0.0]), np.array([[8.0]])],
    )
    first = frozen[0]
    assert follow(frozen, net, 0.25) is None
    assert frozen[0] is first
    np.testing.assert_allclose(frozen[0], [2.5, 7.5])
    np.testing.assert_allclose(frozen[1], [[5.0]])
    np.testing.assert_allclose(net[0], [10, 0])


def test_a_hard_copy_does_not_move_with_the_network():
    frozen, net = [np.zeros(3)], [np.array([1.0, 2.0, 3.0])]
    follow(frozen, net, 1.0)
    net[0] += 100
    np.testing.assert_allclose(frozen[0], [1, 2, 3])


def test_the_first_steps_by_hand():
    # One state with the feature 2 that leads to itself. w: 0, then 0.1 * 1 * 2 = 0.2.
    # The copy is still 0.
    # Second step: the error is 1 - 0.4 = 0.6, so w = 0.32.
    # Then the copy is renewed: 1 + 0.5 * 0.64 - 0.64 = 0.68.
    got = learn(
        np.array([[2.0]]), np.array([[2.0]]), np.array([1.0]), 0.5, 0.1, 3, 2, 1.0
    )
    np.testing.assert_allclose(got, [[0.4], [0.64], [2 * (0.32 + 0.1 * 0.68 * 2)]])


def test_several_states_against_a_plain_loop():
    rng = np.random.default_rng(0)
    x, y, r = rng.normal(size=(5, 3)), rng.normal(size=(5, 3)), rng.normal(size=5)
    got = learn(x, y, r, 0.7, 0.1, 40, 3, 0.4)
    w, old = np.zeros(3), np.zeros(3)
    for n in range(40):
        if n % 3 == 0:
            old = 0.6 * old + 0.4 * w
        w = (
            w
            + 0.1
            * sum((r[i] + 0.7 * old @ y[i] - w @ x[i]) * x[i] for i in range(5))
            / 5
        )
        np.testing.assert_allclose(got[n], x @ w)


def test_without_a_copy_the_values_explode():
    got = learn(X, NEXT, np.ones(2), 0.9, 0.05, 2000, 1, 1.0)
    assert np.abs(got[-1]).max() > 1e6


def test_a_copy_every_hundred_steps_finds_the_values():
    np.testing.assert_allclose(
        learn(X, NEXT, np.ones(2), 0.9, 0.05, 20_000, 100, 1.0)[-1], [10, 10], atol=0.01
    )


def test_a_slow_follower_finds_them_too():
    np.testing.assert_allclose(
        learn(X, NEXT, np.ones(2), 0.9, 0.05, 20_000, 1, 0.01)[-1], [10, 10], atol=0.01
    )


def test_nothing_that_is_passed_to_learn_is_changed():
    x, y, r = X.copy(), NEXT.copy(), np.ones(2)
    learn(x, y, r, 0.9, 0.05, 20, 5, 1.0)
    np.testing.assert_array_equal(x, X)
    np.testing.assert_array_equal(y, NEXT)
    np.testing.assert_array_equal(r, [1, 1])
