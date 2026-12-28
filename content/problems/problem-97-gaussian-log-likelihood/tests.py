import numpy as np

from _load import load_solution

_module = load_solution(__file__)
spread_distance, gaussian_log_density = (
    _module.spread_distance,
    _module.gaussian_log_density,
)


def _random(d=4, seed=0):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(d, d))
    return rng, rng.normal(size=d), A @ A.T + 0.1 * np.eye(d)


def test_one_column_counts_standard_deviations():
    got = spread_distance(
        np.array([[16.0], [10.0], [1.0]]), np.array([10.0]), np.array([[9.0]])
    )
    assert got.shape == (3,) and np.allclose(got, [2, 0, 3])


def test_one_column_is_the_bell_curve():
    x = np.array([[0.0], [1.5], [-4.0]])
    want = np.log(np.exp(-((x[:, 0] - 1) ** 2) / 8) / np.sqrt(2 * np.pi * 4))
    assert np.allclose(
        gaussian_log_density(x, np.array([1.0]), np.array([[4.0]])), want
    )


def test_columns_without_a_slant():
    # Two and three standard deviations along the axes: the root of 4 + 9.
    got = spread_distance(
        np.array([[3.0, 32.0]]), np.array([1.0, 2.0]), np.diag([1.0, 100.0])
    )
    assert np.allclose(got, [np.sqrt(13)])


def test_columns_that_belong_together():
    rng, mean, cov = _random()
    X = rng.normal(size=(7, 4)) * 3
    inverse = np.linalg.inv(cov)
    want = [np.sqrt((x - mean) @ inverse @ (x - mean)) for x in X]
    assert np.allclose(spread_distance(X, mean, cov), want)


def test_the_slant_decides_what_is_strange():
    cov = np.array([[1.0, 0.9], [0.9, 1.0]])
    along, across = spread_distance(
        np.array([[1.0, 1.0], [1.0, -1.0]]), np.zeros(2), cov
    )
    # 2 / 1.9 and 2 / 0.1 are the squares, from the eigenvalues of the matrix.
    assert np.isclose(along**2, 2 / 1.9) and np.isclose(across**2, 2 / 0.1)


def test_the_density_adds_up_to_one():
    cov, mean = np.array([[1.0, 0.6], [0.6, 2.0]]), np.array([0.5, -0.5])
    g = np.linspace(-9, 9, 181)
    X = np.stack(np.meshgrid(g, g), axis=-1).reshape(-1, 2)
    assert np.isclose(
        np.exp(gaussian_log_density(X, mean, cov)).sum() * 0.1**2, 1, atol=1e-6
    )


def test_other_units_of_length():
    # In other coordinates A x, the distance is the same and the density
    # is divided by |det A|.
    rng, mean, cov = _random(3, seed=1)
    X, A = rng.normal(size=(5, 3)), rng.normal(size=(3, 3))
    new = X @ A.T, A @ mean, A @ cov @ A.T
    assert np.allclose(spread_distance(*new), spread_distance(X, mean, cov))
    want = gaussian_log_density(X, mean, cov) - np.log(abs(np.linalg.det(A)))
    assert np.allclose(gaussian_log_density(*new), want)


def test_five_hundred_columns_stay_finite():
    d = 500
    X = np.vstack([np.zeros(d), np.full(d, 0.1)])
    for variance in (0.01, 100.0):
        want = -0.5 * (
            np.array([0, 5 / variance]) + d * np.log(variance) + d * np.log(2 * np.pi)
        )
        with np.errstate(all="raise", under="ignore"):
            assert np.allclose(
                gaussian_log_density(X, np.zeros(d), variance * np.eye(d)), want
            )


def test_nothing_that_is_passed_in_changes():
    rng, mean, cov = _random(3, seed=2)
    X = rng.normal(size=(4, 3))
    copies = X.copy(), mean.copy(), cov.copy()
    gaussian_log_density(X, mean, cov)
    assert all(np.array_equal(a, b) for a, b in zip((X, mean, cov), copies))
