import warnings

import numpy as np

from _load import load_solution

relief_weights = load_solution(__file__).relief_weights


import numpy as np


def slow(X, y):
    """The same with loops over everything."""
    N, D = X.shape
    Z = [
        [(X[i, d] - min(X[:, d])) / (max(X[:, d]) - min(X[:, d])) for d in range(D)]
        for i in range(N)
    ]
    w = [0.0] * D
    for i in range(N):
        far = [sum(abs(a - b) for a, b in zip(Z[i], Z[j])) for j in range(N)]
        hits, misses = (
            [j for j in range(N) if j != i and y[j] == y[i]],
            [j for j in range(N) if y[j] != y[i]],
        )
        if hits and misses:
            hit, miss = (
                min(hits, key=lambda j: far[j]),
                min(misses, key=lambda j: far[j]),
            )
            w = [
                w[d] + (abs(Z[i][d] - Z[miss][d]) - abs(Z[i][d] - Z[hit][d])) / N
                for d in range(D)
            ]
    return w


def test_a_column_that_is_the_label():
    X, y = (
        np.array([[0.0, 5.0], [0.0, 5.0], [1.0, 5.0], [1.0, 5.0]]),
        np.array([0, 0, 1, 1]),
    )
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert relief_weights(X, y).tolist() == [1, 0]


def test_three_rows_by_hand():
    # z = 0, 0.4, 1. The hits of the first two are each other, 0.4 away.
    # The third one has none.
    got = relief_weights(np.array([[0.0], [2.0], [5.0]]), np.array([7, 7, 3]))
    assert np.allclose(got, [((1 - 0.4) + (0.6 - 0.4)) / 3])


def test_it_agrees_with_loops_for_three_classes():
    rng = np.random.default_rng(0)
    for D in (1, 4):
        X, y = (
            rng.normal(size=(40, D)) * 10.0 ** np.arange(D),
            rng.integers(0, 3, size=40),
        )
        got = relief_weights(X, y)
        assert got.shape == (D,) and np.allclose(got, slow(X, y))


def test_the_units_of_the_columns_do_not_matter():
    rng = np.random.default_rng(1)
    X, y = rng.random((50, 3)), rng.integers(0, 2, size=50)
    assert np.allclose(
        relief_weights(X * [1, 1000, 0.01] + [5, -7, 0], y), relief_weights(X, y)
    )


def test_two_switches_are_found_together():
    rng = np.random.default_rng(2)
    X = rng.random((250, 6))
    y = ((X[:, 1] > 0.5) ^ (X[:, 4] > 0.5)).astype(int)
    w = relief_weights(X, y)
    assert (
        set(np.argsort(w)[-2:]) == {1, 4}
        and min(w[1], w[4]) > 2 * np.delete(w, [1, 4]).max()
    )
    assert max(abs(np.corrcoef(X[:, d], y)[0, 1]) for d in (1, 4)) < 0.2


def test_noise_has_a_weight_near_zero():
    rng = np.random.default_rng(3)
    assert (
        np.abs(relief_weights(rng.random((300, 5)), rng.integers(0, 2, size=300))).max()
        < 0.06
    )


def test_a_single_class_says_nothing():
    assert relief_weights(
        np.random.default_rng(4).random((6, 2)), np.zeros(6, dtype=int)
    ).tolist() == [0, 0]


def test_rows_that_occur_twice_are_neighbors_all_the_same():
    X, y = np.array([[0.0], [0.0], [1.0], [0.0]]), np.array([0, 0, 1, 1])
    # Rows 0 and 1: hit 0, miss 0. Row 2: hit 1, miss 1. Row 3: hit 1, miss 0.
    assert np.allclose(relief_weights(X, y), [-0.25])


def test_the_table_stays_as_it_is():
    X, y = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 0.0]]), np.array([0, 0, 1])
    relief_weights(X, y)
    assert X.tolist() == [[1, 2], [3, 4], [5, 0]] and y.tolist() == [0, 0, 1]
