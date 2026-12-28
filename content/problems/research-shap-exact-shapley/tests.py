import itertools

import numpy as np

from _load import load_solution

shapley = load_solution(__file__).shapley


def by_orders(f, x, b):
    """The mean step of each feature over all orders, one after the other."""
    total, orders = np.zeros(len(x)), list(itertools.permutations(range(len(x))))
    for order in orders:
        z, before = b.copy(), f(b.copy())
        for i in order:
            z[i] = x[i]
            now = f(z.copy())
            total[i] += now - before
            before = now
    return total / len(orders)


def test_one_feature_gets_everything():
    assert np.allclose(
        shapley(lambda z: z[0] ** 2, np.array([3.0]), np.array([1.0])), [8]
    )


def test_a_sum_gives_each_its_own_part():
    got = shapley(
        lambda z: 2 * z[0] - z[1] + 5, np.array([1.0, 4.0]), np.array([0.0, 1.0])
    )
    assert np.allclose(got, [2, -3])


def test_what_needs_both_is_divided():
    assert np.allclose(
        shapley(lambda z: z[0] * z[1], np.array([1.0, 6.0]), np.zeros(2)), [3, 3]
    )


def test_a_feature_that_is_not_used_gets_nothing():
    got = shapley(
        lambda z: np.sin(z[0]) * z[2],
        np.array([1.0, 7.0, 2.0]),
        np.array([0.0, 3.0, 1.0]),
    )
    assert np.isclose(got[1], 0)


def test_the_shares_add_up_to_the_difference():
    f = lambda z: float(np.max(z) + z[0] * z[3] - abs(z[1]))
    x, b = np.random.default_rng(0).normal(size=(2, 5))
    assert np.isclose(shapley(f, x, b).sum(), f(x) - f(b))


def test_it_is_the_mean_over_all_orders():
    rng = np.random.default_rng(1)
    W = rng.normal(size=(5, 5))
    f = lambda z: float(np.tanh(W @ z).sum() * z[2])
    x, b = rng.normal(size=(2, 5))
    assert np.allclose(shapley(f, x, b), by_orders(f, x, b))


def test_the_model_is_asked_once_per_set():
    calls = []

    def f(z):
        calls.append(tuple(z))
        z[:] = -1.0
        return float(sum(calls[-1]))

    x = np.arange(1.0, 7.0)
    assert np.allclose(shapley(f, x, np.zeros(6)), np.arange(1.0, 7.0))
    assert (
        len(calls) <= 64
        and len(set(calls)) == len(calls)
        and np.array_equal(x, np.arange(1.0, 7.0))
    )


def test_twelve_features_are_possible():
    f = lambda z: float(z @ np.arange(12) + z[0] * z[11])
    assert np.allclose(
        shapley(f, np.ones(12), np.zeros(12)),
        np.arange(12) + 0.5 * np.isin(np.arange(12), [0, 11]),
    )
