import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
dual_objective, improve_pair, smo = mod.dual_objective, mod.improve_pair, mod.smo


def data(seed, n=16, apart=1.0):
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat([-1, 1], n // 2))
    return rng.normal(size=(n, 2)) + apart * y[:, None], y


def allowed(alpha, y, C):
    return (
        (alpha >= -1e-12).all() and (alpha <= C + 1e-12).all() and abs(alpha @ y) < 1e-9
    )


def test_the_objective_of_two_rows():
    # 3 - 0.5 * (1 * 4 + 4 * 1 - 2 * 2 * 1) = 1.
    K = np.array([[4.0, 1.0], [1.0, 1.0]])
    got = dual_objective(np.array([1.0, 2.0]), np.array([1, -1]), K)
    assert got == pytest.approx(3 - 0.5 * (4 + 4 - 4)) and type(got) is float


def test_the_objective_agrees_with_loops():
    X, y = data(0, n=8)
    alpha, K = np.random.default_rng(1).random(8), X @ X.T
    double = sum(
        alpha[i] * alpha[j] * y[i] * y[j] * K[i, j] for i in range(8) for j in range(8)
    )
    assert dual_objective(alpha, y, K) == pytest.approx(alpha.sum() - double / 2)


def test_two_points_press_equally_hard():
    # At -1 and 1: the street is 2 wide, w = 1, and w = 0.5 * 1 + 0.5 * 1.
    K = np.array([[1.0, -1.0], [-1.0, 1.0]])
    assert np.allclose(
        improve_pair(np.zeros(2), np.array([-1, 1]), K, 10.0, 0, 1), [0.5, 0.5]
    )
    assert np.allclose(
        improve_pair(np.zeros(2), np.array([-1, 1]), K, 0.2, 0, 1), [0.2, 0.2]
    )
    # The only pair there is, (0, 1), belongs to a round.
    assert np.allclose(smo(np.array([-1, 1]), K, 10.0, 1), [0.5, 0.5])


def test_a_step_is_the_best_that_two_rows_can_do():
    rng = np.random.default_rng(2)
    X, y = data(3)
    K, C = X @ X.T, 0.8
    alpha = smo(y, K, C, 1)
    for i, j in ((0, 1), (5, 2), (9, 14), (3, 8), (15, 4), (7, 6)):
        got = improve_pair(alpha, y, K, C, i, j)
        others = np.delete(np.arange(16), [i, j])
        assert np.array_equal(got[others], alpha[others]) and allowed(got, y, C)
        for step in rng.uniform(-C, C, size=200):
            other = alpha.copy()
            other[j] += step
            other[i] -= y[i] * y[j] * step
            if allowed(other, y, C):
                assert dual_objective(other, y, K) <= dual_objective(got, y, K) + 1e-9


def test_the_same_point_twice_changes_nothing():
    K = np.ones((2, 2))
    assert improve_pair(
        np.array([0.3, 0.3]), np.array([1, -1]), K, 1.0, 0, 1
    ).tolist() == [0.3, 0.3]


def test_the_array_that_is_passed_in_stays():
    X, y = data(4)
    alpha = np.zeros(16)
    improve_pair(alpha, y, X @ X.T, 1.0, 0, int(np.flatnonzero(y != y[0])[0]))
    assert not alpha.any()


def test_every_round_makes_it_better():
    X, y = data(5)
    K = X @ X.T
    values = [dual_objective(smo(y, K, 1.0, sweeps), y, K) for sweeps in range(6)]
    assert (
        values[0] == 0
        and all(b >= a - 1e-12 for a, b in zip(values, values[1:]))
        and values[1] > 0
    )
    assert allowed(smo(y, K, 1.0, 3), y, 1.0)


def test_only_the_points_at_the_street_press():
    X = np.array(
        [[0.0, 0.0], [-3.0, 1.0], [-1.0, -4.0], [2.0, 0.0], [5.0, 1.0], [4.0, -3.0]]
    )
    y = np.array([-1, -1, -1, 1, 1, 1])
    alpha = smo(y, X @ X.T, 100.0, 300)
    # The points at (0, 0) and (2, 0) hold it, so w = (1, 0) and both have 1 / 2.
    assert np.allclose(alpha, [0.5, 0, 0, 0.5, 0, 0], atol=1e-3)


def test_it_agrees_with_scikit_learn():
    svm = pytest.importorskip("sklearn.svm")
    X, y = data(6, n=20, apart=0.7)
    K = np.exp(-0.5 * ((X[:, None] - X) ** 2).sum(axis=2))
    model = svm.SVC(kernel="precomputed", C=1.5, tol=1e-8).fit(K, y)
    want = np.zeros(20)
    want[model.support_] = np.abs(model.dual_coef_[0])
    assert np.allclose(smo(y, K, 1.5, 150), want, atol=1e-3)
