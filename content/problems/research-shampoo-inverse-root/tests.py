import numpy as np
import pytest
from solution import matrix_power, whiten

rng = np.random.default_rng(0)


def positive(n, seed=0):
    G = np.random.default_rng(seed).normal(size=(n, n + 3))
    return G @ G.T


def test_a_diagonal_matrix_is_treated_number_by_number():
    np.testing.assert_allclose(
        matrix_power(np.diag([16.0, 81.0]), -0.25), np.diag([1 / 2, 1 / 3]), atol=1e-12
    )


def test_it_is_not_the_root_of_every_entry():
    S = np.array([[2.0, 1.0], [1.0, 2.0]])
    # Eigenvalues 3 and 1
    a, b = (np.sqrt(3) + 1) / 2, (np.sqrt(3) - 1) / 2
    np.testing.assert_allclose(matrix_power(S, 0.5), [[a, b], [b, a]])


def test_four_fourth_roots_make_the_inverse():
    S = positive(5)
    R = matrix_power(S, -0.25)
    np.testing.assert_allclose(R @ R @ R @ R @ S, np.eye(5), atol=1e-8)
    np.testing.assert_allclose(R, R.T, atol=1e-12)


def test_powers_add_up():
    S = positive(4, seed=1)
    np.testing.assert_allclose(
        matrix_power(S, 0.3) @ matrix_power(S, 0.9), matrix_power(S, 1.2)
    )
    np.testing.assert_allclose(matrix_power(S, 1.0), S)
    np.testing.assert_allclose(matrix_power(S, 0.0), np.eye(4), atol=1e-12)


def test_eps_is_added_to_every_eigenvalue():
    np.testing.assert_allclose(
        matrix_power(np.diag([3.0, 0.0]), -0.5, eps=1.0),
        np.diag([0.5, 1.0]),
        atol=1e-12,
    )


def test_a_negative_power_of_zero_is_an_error():
    g = rng.normal(size=(3, 1))
    with pytest.raises(ValueError):
        matrix_power(g @ g.T, -0.25)
    assert np.isfinite(matrix_power(g @ g.T, 0.25)).all()
    assert np.isfinite(matrix_power(g @ g.T, 0)).all()


def test_whitened_data_are_round():
    X = rng.normal(size=(500, 3)) @ rng.normal(size=(3, 3)) + np.array(
        [5.0, -2.0, 100.0]
    )
    Z = whiten(X)
    np.testing.assert_allclose(Z.mean(axis=0), 0, atol=1e-10)
    np.testing.assert_allclose(Z.T @ Z / 500, np.eye(3), atol=1e-8)


def test_round_data_stay_as_they_are():
    X = np.array([[1.0, 1.0], [1.0, -1.0], [-1.0, 1.0], [-1.0, -1.0]])
    np.testing.assert_allclose(whiten(X), X)


def test_nothing_that_is_passed_in_changes():
    S, X = positive(3), rng.normal(size=(20, 2))
    before = S.copy(), X.copy()
    matrix_power(S, -0.5, eps=0.1)
    whiten(X)
    np.testing.assert_array_equal(S, before[0])
    np.testing.assert_array_equal(X, before[1])
