import numpy as np
import pytest

from _load import load_solution

cholesky = load_solution(__file__).cholesky


def some(n, seed=0):
    B = np.random.default_rng(seed).normal(size=(n, n + 2))
    return B @ B.T


def test_two_by_two_by_hand():
    assert np.allclose(cholesky(np.array([[4.0, 6.0], [6.0, 25.0]])), [[2, 0], [3, 4]])


def test_a_diagonal_gives_the_roots():
    assert np.allclose(cholesky(np.diag([1.0, 4.0, 9.0])), np.diag([1, 2, 3]))


def test_three_by_three_by_hand():
    L = np.array([[2.0, 0, 0], [-1, 3, 0], [4, 1, 5]])
    assert np.allclose(cholesky(L @ L.T), L)


def test_a_triangle_with_a_positive_diagonal():
    for n in (1, 2, 5, 12):
        C = some(n, seed=n)
        L = cholesky(C)
        assert (
            np.allclose(L @ L.T, C)
            and np.array_equal(L, np.tril(L))
            and (np.diag(L) > 0).all()
        ), n


def test_a_negative_direction_is_refused():
    for C in (
        [[1.0, 2.0], [2.0, 1.0]],
        [[-1.0, 0.0], [0.0, 1.0]],
        [[2.0, 0, 0], [0, 1, 3], [0, 3, 4]],
    ):
        with pytest.raises(ValueError):
            cholesky(np.array(C))


def test_a_direction_without_any_spread_is_refused():
    for C in (
        [[1.0, 1.0], [1.0, 1.0]],
        [[0.0]],
        [[4.0, 2.0, 0.0], [2.0, 1.0, 0.0], [0.0, 0.0, 1.0]],
    ):
        with pytest.raises(ValueError):
            cholesky(np.array(C))


def test_agrees_with_the_eigenvalues_on_who_passes():
    rng = np.random.default_rng(3)
    for _ in range(60):
        S = rng.normal(size=(3, 3))
        S = S + S.T + 2 * np.eye(3)
        good = np.linalg.eigvalsh(S).min() > 0
        try:
            cholesky(S)
            assert good
        except ValueError:
            assert not good


def test_whole_numbers_and_an_unchanged_matrix():
    C = np.array([[1, 1], [1, 5]])
    assert np.allclose(cholesky(C), [[1, 0], [1, 2]]) and C.tolist() == [[1, 1], [1, 5]]
