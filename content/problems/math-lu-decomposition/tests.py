import numpy as np

from _load import load_solution

_module = load_solution(__file__)
lu_decompose = _module.lu_decompose
lu_solve = _module.lu_solve


def some(n, seed=0):
    """A matrix whose pivots stay far from 0: its diagonal outweighs the rest."""
    rng = np.random.default_rng(seed)
    return rng.normal(size=(n, n)) + 3 * n * np.diag(rng.choice([-1.0, 1.0], size=n))


def test_two_rows_by_hand():
    L, U = lu_decompose(np.array([[2.0, 1.0], [6.0, 8.0]]))
    assert np.allclose(L, [[1, 0], [3, 1]]) and np.allclose(U, [[2, 1], [0, 5]])


def test_both_are_triangles():
    L, U = lu_decompose(some(5))
    assert np.allclose(L, np.tril(L)) and np.allclose(np.diag(L), 1)
    assert np.allclose(U, np.triu(U))


def test_their_product_is_the_matrix():
    for n in (1, 2, 3, 6, 15):
        A = some(n, seed=n)
        L, U = lu_decompose(A)
        assert np.allclose(L @ U, A), n


def test_a_triangle_is_left_as_it_is():
    T = np.array([[2.0, 5.0], [0.0, 3.0]])
    L, U = lu_decompose(T)
    assert np.allclose(L, np.eye(2)) and np.allclose(U, T)


def test_the_two_walks_by_hand():
    # y = (4, 14 - 2 * 4), then x2 = 6 / 3 and x1 = (4 - 2) / 1
    L, U = np.array([[1.0, 0.0], [2.0, 1.0]]), np.array([[1.0, 1.0], [0.0, 3.0]])
    assert np.allclose(lu_solve(L, U, np.array([4.0, 14.0])), [2, 2])


def test_many_loads_on_one_matrix():
    A = some(8, seed=3)
    L, U = lu_decompose(A)
    for b in np.random.default_rng(4).normal(size=(10, 8)):
        assert np.allclose(lu_solve(L, U, b), np.linalg.solve(A, b))


def test_whole_numbers_and_unchanged_inputs():
    A, b = np.array([[2, 1], [1, 3]]), np.array([3, 4])
    L, U = lu_decompose(A)
    before = L.copy(), U.copy()
    assert np.allclose(L @ U, [[2, 1], [1, 3]]) and np.allclose(
        lu_solve(L, U, b), [1, 1]
    )
    assert A.tolist() == [[2, 1], [1, 3]] and b.tolist() == [3, 4]
    assert np.array_equal(L, before[0]) and np.array_equal(U, before[1])
