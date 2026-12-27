import tracemalloc

import numpy as np

from _load import load_solution

squared_distances = load_solution(__file__).squared_distances


def some(N, M, D, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, D)), rng.normal(size=(M, D))


def test_one_pair_by_hand():
    got = squared_distances(np.array([[1.0, 0.0]]), np.array([[4.0, 4.0]]))
    assert got.shape == (1, 1) and np.isclose(got[0, 0], 25)


def test_rows_are_the_first_and_columns_the_second():
    X, Y = some(3, 5, 4)
    assert squared_distances(X, Y).shape == (3, 5)


def test_agrees_with_the_differences():
    for N, M, D in ((3, 5, 4), (4, 4, 2), (6, 1, 3), (2, 7, 1)):
        X, Y = some(N, M, D, seed=N)
        want = [[sum((x - y) ** 2) for y in Y] for x in X]
        assert np.allclose(squared_distances(X, Y), want), (N, M, D)


def test_whole_numbers_go_too():
    X, Y = np.array([[1, 2], [3, 4]]), np.array([[0, 0], [3, 4], [-1, 2]])
    assert np.allclose(squared_distances(X, Y), [[5, 8, 4], [25, 0, 20]])


def test_no_distance_is_negative():
    X = 1000 + some(200, 1, 30, seed=1)[0]
    d = squared_distances(X, X)
    assert (d >= 0).all() and np.isfinite(np.sqrt(d)).all()
    assert np.allclose(np.diag(d), 0, atol=1e-6)


def test_no_array_with_all_differences_is_built():
    X, Y = some(300, 200, 100)
    tracemalloc.start()
    squared_distances(X, Y)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 8_000_000  # all differences take 48,000,000 bytes


def test_nothing_that_was_passed_in_is_changed():
    X, Y = some(3, 2, 4)
    before = X.copy(), Y.copy()
    squared_distances(X, Y)
    assert np.array_equal(X, before[0]) and np.array_equal(Y, before[1])
