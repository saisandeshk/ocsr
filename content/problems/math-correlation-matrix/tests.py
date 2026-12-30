import warnings

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
correlation_matrix = _module.correlation_matrix
twins = _module.twins


def some(N, D, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(N, D)) @ rng.normal(size=(D, D)) + 10 * rng.normal(size=D)


def test_three_columns_by_hand():
    # Around their means: (-1, 0, 1), (1, 0, -1) and (1, -2, 1).
    X = np.array([[1.0, 9.0, 4.0], [2.0, 8.0, 1.0], [3.0, 7.0, 4.0]])
    assert np.allclose(correlation_matrix(X), [[1, -1, 0], [-1, 1, 0], [0, 0, 1]])


def test_a_row_and_a_column_for_each_feature():
    assert correlation_matrix(some(9, 4)).shape == (4, 4) and correlation_matrix(
        some(3, 6)
    ).shape == (6, 6)


def test_agrees_with_numpy():
    for N, D in ((5, 5), (40, 3), (12, 8)):
        X = some(N, D, seed=N)
        assert np.allclose(correlation_matrix(X), np.corrcoef(X, rowvar=False)), (N, D)


def test_a_constant_column_goes_with_nothing():
    X = np.column_stack([[1.0, 2.0, 4.0], [0.1, 0.1, 0.1], [3.0, 1.0, 1.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        R = correlation_matrix(X)
        pairs = twins(X, limit=0.5)
    assert (
        R[1].tolist() == [0, 1, 0]
        and R[:, 1].tolist() == [0, 1, 0]
        and pairs == [(0, 2)]
    )


def test_the_diagonal_is_exactly_one():
    for seed in range(5):
        assert np.diag(correlation_matrix(some(7, 6, seed=seed))).tolist() == [1] * 6


def test_twins_in_other_units_and_upside_down():
    a, b, noise = np.random.default_rng(1).normal(size=(3, 30))
    X = np.column_stack([a, b, noise, 2.54 * a + 3, -b])
    assert twins(X) == [(0, 3), (1, 4)]


def test_the_limit_can_be_chosen():
    X = np.array([[1.0, 1.0], [2.0, 3.0], [3.0, 2.0]])
    # The correlation is 0.5.
    assert twins(X, limit=0.49) == [(0, 1)] and twins(X, limit=0.51) == []
    # Columns of 1 and -1 that agree in 12 of 16 rows: exactly 8 / 16.
    a = np.repeat([1.0, -1.0], 8)
    b = a.copy()
    b[[0, 1, 8, 9]] *= -1
    assert twins(np.column_stack([a, b]), limit=0.5) == [(0, 1)]


def test_three_of_a_kind_are_three_pairs():
    t = np.arange(5.0)
    got = twins(np.column_stack([t, -t, 3 * t]))
    assert got == [(0, 1), (0, 2), (1, 2)] and all(
        type(i) is int for pair in got for i in pair
    )


def test_the_table_stays_as_it_was():
    X = some(6, 3)
    before = X.copy()
    twins(X)
    assert np.array_equal(X, before)
