import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
cubic_sparsity, prune_gradually = mod.cubic_sparsity, mod.prune_gradually


def error(X, y, w):
    return np.mean((X @ w - y) ** 2)


def sensors(seed, n=200):
    """Six columns that say nearly the same, and two that say something else."""
    rng = np.random.default_rng(seed)
    a, b, c = rng.normal(size=(3, n))
    return np.column_stack(
        [a + 0.1 * rng.normal(size=n) for _ in range(6)] + [b, c]
    ), 3 * a + 2 * b + 1.9 * c


def test_the_last_round_reaches_the_target():
    assert cubic_sparsity(5, 5, 0.9) == 0.9 and cubic_sparsity(1, 1, 0.3) == 0.3


def test_the_share_after_half_of_the_rounds():
    assert math.isclose(cubic_sparsity(2, 4, 0.8), 0.7) and math.isclose(
        cubic_sparsity(1, 4, 0.64), 0.37
    )


def test_most_go_in_the_first_rounds():
    shares = [0] + [cubic_sparsity(t, 10, 0.9) for t in range(1, 11)]
    steps = np.diff(shares)
    assert (steps > 0).all() and (np.diff(steps) < 0).all()


def test_so_many_weights_are_left_as_was_asked_for():
    X, y = sensors(0)
    for target, left in ((0.0, 8), (0.25, 6), (0.5, 4), (0.75, 2)):
        assert np.count_nonzero(prune_gradually(X, y, target, steps=5)) == left


def test_nothing_to_prune_gives_the_best_weights():
    rng = np.random.default_rng(1)
    X, w = rng.normal(size=(30, 4)), np.array([1.0, -2.0, 0.5, 3.0])
    np.testing.assert_allclose(prune_gradually(X, X @ w, 0.0, 3), w)


def test_the_weights_learn_again_after_the_last_round():
    X, y = sensors(2)
    w = prune_gradually(X, y, 0.75, steps=3)
    keep = w != 0
    best = np.linalg.lstsq(X[:, keep], y, rcond=None)[0]
    np.testing.assert_allclose(w[keep], best)


def test_in_one_round_what_is_shared_is_lost():
    for seed in range(5):
        X, y = sensors(seed)
        once, slowly = (
            prune_gradually(X, y, 0.75, steps=1),
            prune_gradually(X, y, 0.75, steps=4),
        )
        assert not once[:6].any()
        assert (
            np.count_nonzero(slowly[:6]) == 1
            and error(X, y, slowly) < error(X, y, once) / 2
        )


def test_the_data_stay_as_they_are():
    X, y = sensors(3)
    copies = X.copy(), y.copy()
    prune_gradually(X, y, 0.5, 2)
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
