import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
radius, error_lines, prediction_set = mod.radius, mod.error_lines, mod.prediction_set


def fit_errors(X, y, x_new, z, lam):
    """The errors of all rows after a fit that knows the new row with the target z."""
    rows, targets = np.vstack([X, x_new]), np.append(y, z)
    padded = np.vstack([rows, np.sqrt(lam) * np.eye(X.shape[1])])
    w = np.linalg.lstsq(padded, np.append(targets, np.zeros(X.shape[1])), rcond=None)[0]
    return targets - rows @ w


def belongs(X, y, x_new, z, lam, k):
    errors = abs(fit_errors(X, y, x_new, z, lam))
    return (errors[:-1] < errors[-1]).sum() < k


def data(n, d, seed, wild=True):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, d))
    noise = rng.standard_cauchy(n) if wild else rng.normal(size=n)
    return X, np.sin(3 * X[:, 0]) + 0.3 * noise


def test_the_radius_is_the_error_at_rank_k():
    errors = np.array([3.5, 1.0, 6.0, 0.5, 2.0, 4.0, 1.5, 3.0, 2.5])
    before = errors.copy()
    assert radius(errors, 0.2) == 4.0
    assert radius(errors, 0.1) == 6.0
    assert radius(errors, 0.05) == math.inf
    assert radius(errors, 0.7) == 1.5
    assert radius(np.arange(1.0, 20.0), 0.1) == 18
    assert (errors == before).all()


def test_error_lines_agree_with_a_new_fit():
    X, y = data(7, 3, seed=0)
    x_new = np.array([0.5, -1.0, 2.0])
    a, b = error_lines(X, y, x_new, lam=0.5)
    assert a.shape == b.shape == (8,)
    for z in (0.0, 1.0, -30.0):
        np.testing.assert_allclose(
            a + b * z, fit_errors(X, y, x_new, z, 0.5), atol=1e-9
        )


def test_one_row_against_one():
    a, b = error_lines(np.array([[1.0]]), np.array([4.0]), np.array([1.0]), lam=1.0)
    np.testing.assert_allclose([a, b], [[8 / 3, -4 / 3], [-1 / 3, 2 / 3]], atol=1e-12)
    found = prediction_set(
        np.array([[1.0]]), np.array([4.0]), np.array([1.0]), 1.0, 0.5
    )
    np.testing.assert_allclose(found, [(-4.0, 4.0)], atol=1e-6)


@pytest.mark.parametrize("seed", range(4))
def test_the_set_agrees_with_trying_every_value(seed):
    X, y = data(12, 2, seed)
    x_new = np.random.default_rng(seed + 50).normal(size=2)
    for alpha, k in ((0.1, 12), (0.3, 10), (0.6, 6)):
        found = prediction_set(X, y, x_new, 0.2, alpha)
        assert all(low < high for low, high in found)
        assert all(a[1] < b[0] for a, b in zip(found, found[1:]))
        for z in np.linspace(-12, 12, 481):
            edges = [edge for pair in found for edge in pair]
            if min(abs(z - edge) for edge in edges) > 1e-4:
                inside = any(low <= z <= high for low, high in found)
                assert inside == belongs(X, y, x_new, z, 0.2, k)


@pytest.mark.parametrize("n, d, wild", [(10, 1, True), (20, 2, True), (30, 4, False)])
def test_exactly_k_rows_are_covered_by_the_others(n, d, wild):
    X, y = data(n, d, seed=n, wild=wild)
    for alpha, share in ((0.1, 0.9), (0.3, 0.7), (0.5, 0.5)):
        covered = 0
        for i in range(n):
            rest = np.arange(n) != i
            found = prediction_set(X[rest], y[rest], X[i], 0.3, alpha)
            covered += any(low <= y[i] <= high for low, high in found)
        assert covered == round(n * share)


def test_too_few_rows_allow_everything():
    X, y = data(9, 2, seed=5)
    assert prediction_set(X, y, X[0] + 1, 0.1, alpha=0.05) == [(-math.inf, math.inf)]


def test_a_new_row_far_away_can_be_anything():
    X, y = data(15, 2, seed=6)
    found = prediction_set(X, y, np.array([1000.0, 1000.0]), 0.1, alpha=0.2)
    assert found[0][0] == -math.inf and found[-1][1] == math.inf


def test_rows_that_occur_twice_do_not_break_the_set():
    X, y = data(8, 2, seed=7, wild=False)
    X, y = np.vstack([X, X]), np.append(y, y)
    found = prediction_set(X, y, np.array([0.3, 0.3]), 0.1, alpha=0.2)
    assert len(found) == 1
    low, high = found[0]
    k = math.ceil(17 * 0.8)
    assert belongs(X, y, np.array([0.3, 0.3]), low + 1e-5, 0.1, k)
    assert not belongs(X, y, np.array([0.3, 0.3]), low - 1e-5, 0.1, k)
    assert not belongs(X, y, np.array([0.3, 0.3]), high + 1e-5, 0.1, k)


def test_nothing_that_is_passed_in_is_changed():
    X, y = data(6, 2, seed=8)
    x_new = np.array([1.0, 2.0])
    before = X.copy(), y.copy()
    prediction_set(X, y, x_new, 0.1, 0.3)
    assert (
        (X == before[0]).all() and (y == before[1]).all() and x_new.tolist() == [1, 2]
    )
