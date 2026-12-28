import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
lda_fit, lda_scores = mod.lda_fit, mod.lda_scores


def clouds(seed, counts=(60, 90, 30), D=2):
    """Slanted clouds with a common covariance and different sizes, in a mixed order."""
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat(range(len(counts)), counts))
    slant, centers = rng.normal(size=(D, D)), 2 * rng.normal(size=(len(counts), D))
    return rng.normal(size=(len(y), D)) @ slant + centers[y], y


def test_means_and_shares_of_six_points():
    X = np.array(
        [[0.0, 0.0], [2.0, 0.0], [1.0, 3.0], [5.0, 5.0], [7.0, 5.0], [6.0, 8.0]]
    )
    means, cov, shares = lda_fit(X, np.array([0, 0, 0, 1, 1, 1]))
    assert np.allclose(means, [[1, 1], [6, 6]]) and np.allclose(shares, [0.5, 0.5])
    # In both classes the distances to the mean are (-1, -1), (1, -1), (0, 2).
    # Divided by 6 - 2.
    assert np.allclose(cov, [[1, 0], [0, 3]])


def test_the_covariance_is_the_one_inside_the_classes():
    X, y = clouds(0, D=3)
    _, cov, _ = lda_fit(X, y)
    parts = [np.cov(X[y == k].T) * (np.sum(y == k) - 1) for k in range(3)]
    assert np.allclose(cov, sum(parts) / (len(X) - 3))


def test_the_score_on_a_line():
    # Means 0 and 4, variance 2, shares 1/4 and 3/4.
    got = lda_scores(
        np.array([[1.0], [3.0]]),
        np.array([[0.0], [4.0]]),
        np.array([[2.0]]),
        np.array([0.25, 0.75]),
    )
    assert np.allclose(
        got,
        [[np.log(0.25), 2 - 4 + np.log(0.75)], [np.log(0.25), 6 - 4 + np.log(0.75)]],
    )


def test_differences_of_scores_are_differences_of_log_densities():
    X, y = clouds(1, D=4)
    means, cov, shares = lda_fit(X, y)
    got = lda_scores(X[:20], means, cov, shares)
    assert got.shape == (20, 3)
    inv = np.linalg.inv(cov)
    want = [
        [-0.5 * (x - m) @ inv @ (x - m) + np.log(p) for m, p in zip(means, shares)]
        for x in X[:20]
    ]
    assert np.allclose(got - got[:, :1], np.array(want) - np.array(want)[:, :1])


def test_a_rare_class_needs_better_reasons():
    means, cov = np.array([[0.0], [2.0]]), np.eye(1)
    middle = np.array([[1.0]])
    even, rare = (
        lda_scores(middle, means, cov, np.array(p)) for p in ([0.5, 0.5], [0.99, 0.01])
    )
    assert np.isclose(even[0, 0], even[0, 1]) and np.isclose(
        rare[0, 0] - rare[0, 1], np.log(99)
    )


def test_slanted_clouds_are_told_apart_where_the_nearest_center_fails():
    rng = np.random.default_rng(2)
    y = np.repeat([0, 1], 300)
    both = 3 * rng.normal(size=600)
    X = np.column_stack([both + y, both]) + 0.15 * rng.normal(size=(600, 2))
    model = lda_fit(X, y)
    nearest = ((X[:, None] - model[0]) ** 2).sum(axis=2).argmin(axis=1)
    assert (nearest == y).mean() < 0.65 and (
        lda_scores(X, *model).argmax(axis=1) == y
    ).mean() > 0.97


def test_it_agrees_with_scikit_learn():
    module = pytest.importorskip("sklearn.discriminant_analysis")
    X, y = clouds(3, counts=(50, 20, 80, 40), D=3)
    means, cov, shares = lda_fit(X, y)
    # It divides the covariance by N, and not by N - K.
    scores = lda_scores(X, means, cov * 186 / 190, shares)
    p = np.exp(scores - scores.max(axis=1, keepdims=True))
    model = module.LinearDiscriminantAnalysis().fit(X, y)
    assert np.allclose(
        p / p.sum(axis=1, keepdims=True), model.predict_proba(X), atol=1e-6
    )


def test_the_data_stay_as_they_are():
    X, y = clouds(4)
    copies = X.copy(), y.copy()
    lda_scores(X, *lda_fit(X, y))
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
