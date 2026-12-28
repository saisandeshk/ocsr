import tracemalloc

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
rbf_kernel, scale_gamma, classify = mod.rbf_kernel, mod.scale_gamma, mod.classify


import numpy as np
import pytest


def test_the_similarity_at_a_known_distance():
    # A triangle with the sides 3, 4 and 5.
    got = rbf_kernel(np.array([[0.0, 0.0]]), np.array([[3.0, 4.0], [0.0, 0.0]]), 0.1)
    assert np.allclose(got, [[np.exp(-2.5), 1.0]])


def test_all_pairs_agree_with_loops():
    rng = np.random.default_rng(0)
    X, Z = rng.normal(size=(5, 3)), rng.normal(size=(8, 3))
    want = [
        [np.exp(-0.7 * sum((a - b) ** 2 for a, b in zip(x, z))) for z in Z] for x in X
    ]
    got = rbf_kernel(X, Z, 0.7)
    assert got.shape == (5, 8) and np.allclose(got, want)


def test_far_away_from_zero_nothing_is_above_one():
    X = 1e4 + np.random.default_rng(1).normal(size=(200, 7))
    K = rbf_kernel(X, X, 5.0)
    assert K.max() <= 1 and np.allclose(np.diag(K), 1, atol=1e-3)


def test_there_is_no_array_with_three_axes():
    X = np.random.default_rng(2).normal(size=(300, 200))
    tracemalloc.start()
    rbf_kernel(X, X, 0.01)
    most = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert most < 20e6


def test_the_guess_uses_one_variance_for_the_table():
    # The numbers 0, 2, 4, 6 have the variance 5. Column by column, it would be 4.
    X = np.array([[0.0, 2.0], [4.0, 6.0]])
    got = scale_gamma(X)
    assert got == pytest.approx(1 / (2 * 5)) and type(got) is float


def test_with_the_guess_similarities_do_not_depend_on_the_columns():
    rng = np.random.default_rng(3)
    for D in (30, 300, 3000):
        X = rng.normal(5, 4, size=(60, D))
        apart = rbf_kernel(X, X, scale_gamma(X))[np.triu_indices(60, k=1)]
        assert np.median(apart) == pytest.approx(np.exp(-2), rel=0.15)


def test_the_closer_group_wins():
    X, y = np.array([[0.0], [1.0], [5.0]]), np.array([0, 0, 1])
    got = classify(X, y, np.array([[0.5], [2.5], [3.5], [6.0]]), gamma=0.5)
    # At 2.5: exp(-3.125) + exp(-1.125) against exp(-3.125).
    assert got.tolist() == [0, 0, 1, 1]


def test_the_sum_counts_and_not_the_nearest_row():
    # One row of class 1 at the distance 1, and four of class 0 at the distance 1.5.
    X, y = np.array([[1.0], [-1.5], [-1.5], [-1.5], [-1.5]]), np.array([1, 0, 0, 0, 0])
    assert classify(X, y, np.zeros((1, 1)), gamma=0.5).tolist() == [0]
    assert classify(X, y, np.zeros((1, 1)), gamma=5.0).tolist() == [1]


def test_whoever_sees_nothing_says_zero():
    rng = np.random.default_rng(4)
    y = np.arange(40) % 2
    X, X_new = rng.normal(size=(2, 40, 1500))
    X[:, 0] += 12 * y
    X_new[:, 0] += 12 * y
    assert not classify(X, y, X_new, 1.0).any()
    assert (classify(X, y, X_new, scale_gamma(X)) == y).mean() > 0.9
