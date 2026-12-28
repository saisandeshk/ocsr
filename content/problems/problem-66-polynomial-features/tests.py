from math import comb

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
products = _module.products
expand = _module.expand


def test_powers_of_a_single_feature():
    assert products(1, 3) == [(), (0,), (0, 0), (0, 0, 0)]
    assert np.allclose(
        expand(np.array([[2.0], [-3.0]]), 3), [[1, 2, 4, 8], [1, -3, 9, -27]]
    )


def test_three_features_and_two_factors():
    want = [(), (0,), (1,), (2,), (0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)]
    assert products(3, 2) == want
    got = expand(np.array([[2.0, 3.0, 5.0]]), 2)
    assert np.allclose(got, [[1, 2, 3, 5, 4, 6, 10, 9, 15, 25]])


def test_only_the_one_for_degree_zero():
    assert products(4, 0) == [()]
    assert np.allclose(
        expand(np.array([[7.0, 8.0], [9.0, 1.0], [0.0, 0.0]]), 0), np.ones((3, 1))
    )


def test_each_product_occurs_once():
    for D, degree in ((2, 5), (4, 3), (5, 2)):
        got = products(D, degree)
        assert len(got) == len(set(got)) == comb(D + degree, D), (D, degree)
        assert all(list(t) == sorted(t) for t in got)


def test_a_row_for_each_example():
    X = np.random.default_rng(0).normal(size=(7, 3))
    table = expand(X, 3)
    assert table.shape == (7, 20)
    for row, x in zip(table, X):
        assert np.allclose(row, [np.prod([x[i] for i in t]) for t in products(3, 3)])


def test_a_circle_becomes_a_flat_border():
    X = np.random.default_rng(1).uniform(-2, 2, size=(200, 2))
    # x0^2 + x1^2 - 1 is a mixture of the columns 1, x0, x1, x0^2, x0 x1, x1^2.
    score = expand(X, 2) @ np.array([-1, 0, 0, 1, 0, 1])
    assert np.array_equal(score > 0, np.hypot(X[:, 0], X[:, 1]) > 1)


def test_the_table_stays_as_it_was():
    X = np.array([[1, 2], [3, 4]])
    expand(X, 2)
    assert X.tolist() == [[1, 2], [3, 4]]
