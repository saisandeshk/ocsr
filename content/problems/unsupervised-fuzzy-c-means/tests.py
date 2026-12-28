import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
memberships, fuzzy_c_means = mod.memberships, mod.fuzzy_c_means


import numpy as np
import pytest


def test_a_point_three_times_as_far_from_one_center():
    # Squared distances 1 and 9.
    X, centers = np.array([[1.0]]), np.array([[0.0], [4.0]])
    assert np.allclose(memberships(X, centers), [[0.9, 0.1]])
    assert np.allclose(memberships(X, centers, m=3.0), [[0.75, 0.25]])


def test_each_membership_agrees_with_the_formula():
    rng = np.random.default_rng(0)
    X, centers = rng.normal(size=(9, 3)), rng.normal(size=(4, 3))
    u = memberships(X, centers, 1.7)
    d = [[sum((a - b) ** 2 for a, b in zip(x, c)) for c in centers] for x in X]
    want = [
        [1 / sum((row[k] / other) ** (1 / 0.7) for other in row) for k in range(4)]
        for row in d
    ]
    assert u.shape == (9, 4) and np.allclose(u, want)


def test_a_point_on_a_center_belongs_to_it():
    centers = np.array([[0.0, 0.0], [5.0, 5.0], [0.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = memberships(np.array([[5.0, 5.0], [0.0, 0.0]]), centers)
    assert np.allclose(got, [[0, 1, 0], [0.5, 0, 0.5]])


def test_far_away_all_groups_get_the_same():
    got = memberships(
        np.array([[3.0, 0.0], [3.0, 1e6]]), np.array([[0.0, 0.0], [6.0, 0.0]])
    )
    assert np.allclose(got, 0.5)


def test_close_to_one_it_becomes_hard():
    rng = np.random.default_rng(1)
    X, centers = 1e-3 * rng.normal(size=(50, 2)), 1e-3 * rng.normal(size=(3, 2))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        u = memberships(X, centers, 1.0001)
    hard = ((X[:, None] - centers) ** 2).sum(axis=2).argmin(axis=1)
    assert (
        np.isfinite(u).all()
        and np.array_equal(u.argmax(axis=1), hard)
        and np.median(u.max(axis=1)) > 0.999
    )


def test_one_round_moves_the_centers_to_weighted_means():
    X, start = np.array([[0.0], [1.0], [9.0]]), np.array([[-1.0], [10.0]])
    u = memberships(X, start, 2.0)
    want = [
        sum(u[n, k] ** 2 * X[n, 0] for n in range(3))
        / sum(u[n, k] ** 2 for n in range(3))
        for k in range(2)
    ]
    centers, after = fuzzy_c_means(X, start, 2.0, rounds=1)
    assert np.allclose(centers[:, 0], want) and np.allclose(
        after, memberships(X, centers, 2.0)
    )


def test_two_heaps_are_found():
    rng = np.random.default_rng(2)
    X = np.vstack([rng.normal(size=(40, 2)), rng.normal(size=(40, 2)) + [10, 0]])
    centers, u = fuzzy_c_means(X, X[[0, 1]])
    order = centers[:, 0].argsort()
    assert (
        np.allclose(centers[order], [[0, 0], [10, 0]], atol=0.5)
        and u[:40, order[0]].min() > 0.8
    )


def test_the_sum_that_is_minimized_never_rises():
    rng = np.random.default_rng(3)
    X = rng.normal(size=(30, 2))
    sums = []
    for rounds in range(8):
        centers, u = fuzzy_c_means(X, X[:3], 1.8, rounds)
        sums.append((u**1.8 * ((X[:, None] - centers) ** 2).sum(axis=2)).sum())
    assert all(b <= a + 1e-12 for a, b in zip(sums, sums[1:]))


def test_no_rounds_and_a_wrong_fuzzifier():
    X, start = np.array([[0.0], [2.0]]), np.array([[0.0], [3.0]])
    centers, u = fuzzy_c_means(X, start, rounds=0)
    assert centers.tolist() == [[0], [3]] and np.allclose(u, [[1, 0], [0.2, 0.8]])
    fuzzy_c_means(X, start)
    assert X.tolist() == [[0], [2]] and start.tolist() == [[0], [3]]
    with pytest.raises(ValueError):
        fuzzy_c_means(X, start, m=1.0)
