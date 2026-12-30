from itertools import combinations

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
project = _module.project
stretch = _module.stretch


def test_the_quotients_of_three_points_by_hand():
    X = np.array([[0.0, 0.0], [3.0, 4.0], [0.0, 1.0]])
    Y = np.array([[0.0], [10.0], [0.5]])
    # The distances are 5, 1 and sqrt(18) in X, and 10, 0.5 and 9.5 in Y.
    low, high = stretch(X, Y)
    assert np.isclose(low, 0.5) and np.isclose(high, 9.5 / 18**0.5)
    assert isinstance(low, float) and isinstance(high, float)


def test_the_same_points_are_not_stretched():
    X = np.random.default_rng(0).normal(size=(9, 4))
    assert np.allclose(stretch(X, X), 1) and np.allclose(stretch(X, 3 * X), 3)


def test_agrees_with_a_loop_over_all_pairs():
    rng = np.random.default_rng(1)
    X, Y = rng.normal(size=(12, 7)) + 5, rng.normal(size=(12, 3))
    q = [
        np.linalg.norm(Y[i] - Y[j]) / np.linalg.norm(X[i] - X[j])
        for i, j in combinations(range(12), 2)
    ]
    assert np.allclose(stretch(X, Y), (min(q), max(q)))


def test_the_projection_uses_the_numbers_as_described():
    X = np.random.default_rng(2).normal(size=(5, 8))
    R = np.random.default_rng(7).normal(size=(8, 3)) / 3**0.5
    got = project(X, 3, np.random.default_rng(7))
    assert got.shape == (5, 3) and np.allclose(got, X @ R)
    # A single column is allowed, and there is nothing to divide by.
    one = np.random.default_rng(7).normal(size=(8, 1))
    assert np.allclose(project(X, 1, np.random.default_rng(7)), X @ one)


def test_lengths_are_right_on_average():
    x = np.arange(20.0)[None, :]
    rng = np.random.default_rng(3)
    squares = [np.sum(project(x, 5, rng) ** 2) for _ in range(4000)]
    assert np.isclose(np.mean(squares), np.sum(x**2), rtol=0.05)


def test_more_columns_keep_the_distances_better():
    rng = np.random.default_rng(4)
    X = rng.normal(size=(40, 2000))
    off = []
    for k in (10, 100, 1000):
        low, high = stretch(X, project(X, k, rng))
        off.append(max(1 - low, high - 1))
    assert off[0] > 2 * off[1] > 4 * off[2] and off[2] < 0.12


def test_no_column_at_all_is_refused():
    with pytest.raises(ValueError):
        project(np.ones((2, 3)), 0, np.random.default_rng(0))


def test_the_table_stays_as_it_was():
    X = np.array([[1.0, 2.0], [3.0, 5.0]])
    stretch(X, project(X, 2, np.random.default_rng(0)))
    assert X.tolist() == [[1, 2], [3, 5]]
