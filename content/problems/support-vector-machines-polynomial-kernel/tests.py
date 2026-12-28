import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
polynomial_kernel, expand, how_many = mod.polynomial_kernel, mod.expand, mod.how_many


import numpy as np


def test_the_kernel_of_two_rows():
    # (1 * 3 + 2 * 4 + 1) ** 2 = 144.
    assert np.allclose(
        polynomial_kernel(np.array([[1.0, 2.0]]), np.array([[3.0, 4.0]])), [[144]]
    )


def test_degree_and_constant_are_used():
    x, z = np.array([[1.0, 2.0]]), np.array([[-1.0, 0.0]])
    assert np.allclose(polynomial_kernel(x, z, degree=3, coef0=0.0), [[-1]])
    assert np.allclose(polynomial_kernel(x, z, degree=3, coef0=3.0), [[8]])


def test_there_is_a_row_for_x_and_a_column_for_z():
    rng = np.random.default_rng(0)
    X, Z = rng.normal(size=(4, 3)), rng.normal(size=(6, 3))
    got = polynomial_kernel(X, Z, degree=4, coef0=0.5)
    want = [[(sum(a * b for a, b in zip(x, z)) + 0.5) ** 4 for z in Z] for x in X]
    assert got.shape == (4, 6) and np.allclose(got, want)


def test_degree_one_without_constant_is_the_dot_product():
    X = np.random.default_rng(1).normal(size=(5, 2))
    assert np.allclose(
        polynomial_kernel(X, X, degree=1, coef0=0.0), np.einsum("nd,md->nm", X, X)
    )


def test_the_long_way_gives_the_same_numbers():
    rng = np.random.default_rng(2)
    for D in (1, 2, 5):
        X, Z = rng.normal(size=(7, D)), rng.normal(size=(3, D))
        A, B = expand(X), expand(Z)
        assert A.shape == (7, (D + 1) * (D + 2) // 2) and B.shape == (
            3,
            (D + 1) * (D + 2) // 2,
        )
        assert np.allclose(A @ B.T, [[(x @ z + 1) ** 2 for z in Z] for x in X])


def test_a_line_in_the_large_space_is_a_circle_in_the_small_one():
    rng = np.random.default_rng(3)
    X = rng.uniform(-2, 2, size=(300, 2))
    inside = (X**2).sum(axis=1) < 2
    A = expand(X)
    w = np.linalg.lstsq(
        A, np.where(inside, 1.0, -1.0) * np.abs(2 - (X**2).sum(axis=1)), rcond=None
    )[0]
    assert np.array_equal(A @ w > 0, inside)


def test_the_number_of_products_counted_one_by_one():
    for D, degree in ((1, 4), (2, 2), (3, 3), (4, 2), (5, 0)):
        words = {
            c
            for g in range(degree + 1)
            for c in itertools.combinations_with_replacement(range(D), g)
        }
        assert how_many(D, degree) == len(words)


def test_the_number_is_exact_for_large_spaces():
    assert (
        how_many(784, 2) == 785 * 786 // 2
        and how_many(10_000, 6) == how_many(10_000, 5) * 10_006 // 6
    )
    assert type(how_many(784, 5)) is int
