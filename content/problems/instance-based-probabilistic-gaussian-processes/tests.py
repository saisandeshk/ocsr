import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
gp_predict, log_evidence = mod.gp_predict, mod.log_evidence


def kernel(A, B, length, variance):
    return variance * np.exp(-((A[:, None] - B) ** 2).sum(axis=2) / (2 * length**2))


def places(seed, N=8, M=5, D=2):
    rng = np.random.default_rng(seed)
    X = rng.uniform(-2, 2, size=(N, D))
    return X, np.sin(X.sum(axis=1)), rng.uniform(-2, 2, size=(M, D))


def test_one_measurement_by_hand():
    # Similarity exp(-0.5) at the distance 1, and 1 + 0.25 on the diagonal.
    mean, std = gp_predict(
        np.array([[0.0]]), np.array([5.0]), np.array([[1.0], [0.0]]), 1.0, 1.0, 0.25
    )
    r = np.exp(-0.5)
    assert np.allclose(mean, [4 * r, 4]) and np.allclose(
        std**2, [1 - r * r / 1.25, 0.2]
    )


def test_the_formulas_with_an_inverse():
    X, y, X_new = places(0)
    mean, std = gp_predict(X, y, X_new, 0.8, 2.0, 0.1)
    k = lambda a, b: 2.0 * np.exp(-((a - b) ** 2).sum() / (2 * 0.8**2))
    inverse = np.linalg.inv(
        [[k(a, b) + 0.1 * (i == j) for j, b in enumerate(X)] for i, a in enumerate(X)]
    )
    for m, s, x in zip(mean, std, X_new):
        near = np.array([k(a, x) for a in X])
        assert m == pytest.approx(near @ inverse @ y) and s**2 == pytest.approx(
            2.0 - near @ inverse @ near
        )
    assert mean.shape == std.shape == (5,)


def test_measured_places_are_known_and_far_ones_are_not():
    X, y, _ = places(1)
    mean, std = gp_predict(X, y, np.vstack([X, [[90.0, 90.0]]]), 1.0, 4.0, 1e-8)
    assert np.allclose(mean[:-1], y, atol=1e-3) and (std[:-1] < 1e-3).all()
    assert mean[-1] == pytest.approx(0) and std[-1] == pytest.approx(2.0)


def test_the_measured_values_do_not_change_the_uncertainty():
    X, y, X_new = places(2)
    a, b = (
        gp_predict(X, values, X_new, 1.0, 1.0, 0.01)[1] for values in (y, 100 * y - 7)
    )
    assert np.allclose(a, b)


def test_rounding_gives_no_nan():
    X = np.linspace(0, 1, 30)[:, None]
    std = gp_predict(X, X[:, 0], X, 5.0, 1.0, 1e-13)[1]
    assert np.isfinite(std).all() and (std >= 0).all()


def test_the_evidence_is_a_normal_density():
    X, y, _ = places(3, N=3)
    K = kernel(X, X, 0.7, 1.5) + 0.2 * np.eye(3)
    want = np.exp(-0.5 * y @ np.linalg.inv(K) @ y) / np.sqrt(
        (2 * np.pi) ** 3 * np.linalg.det(K)
    )
    got = log_evidence(X, y, 0.7, 1.5, 0.2)
    assert got == pytest.approx(np.log(want)) and type(got) is float


def test_five_hundred_points_do_not_break_the_determinant():
    X = np.arange(500.0)[:, None] * 100
    got = log_evidence(X, np.zeros(500), 1.0, 0.04, 0.01)
    assert got == pytest.approx(-0.5 * 500 * (np.log(0.05) + np.log(2 * np.pi)))


def test_the_evidence_finds_the_length_that_made_the_curve():
    rng = np.random.default_rng(4)
    X = np.sort(rng.uniform(0, 30, size=(120, 1)), axis=0)
    K = kernel(X, X, 2.0, 1.0) + 0.01 * np.eye(120)
    y = np.linalg.cholesky(K) @ rng.normal(size=120)
    lengths = (0.2, 0.7, 2.0, 6.0, 20.0)
    assert max(lengths, key=lambda l: log_evidence(X, y, l, 1.0, 0.01)) == 2.0


def test_it_agrees_with_scikit_learn():
    module = pytest.importorskip("sklearn.gaussian_process")
    X, y, X_new = places(5)
    k = module.kernels.ConstantKernel(1.7, "fixed") * module.kernels.RBF(0.9, "fixed")
    model = module.GaussianProcessRegressor(k, alpha=0.05, optimizer=None).fit(X, y)
    for ours, theirs in zip(
        gp_predict(X, y, X_new, 0.9, 1.7, 0.05), model.predict(X_new, return_std=True)
    ):
        assert np.allclose(ours, theirs)
    assert log_evidence(X, y, 0.9, 1.7, 0.05) == pytest.approx(
        model.log_marginal_likelihood_value_
    )
