import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gaussian_log_likelihood, gaussian_nb_fit, gaussian_nb_predict = (
    mod.gaussian_log_likelihood,
    mod.gaussian_nb_fit,
    mod.gaussian_nb_predict,
)


import numpy as np
import pytest


def rows(seed, counts=(30, 50, 20), D=3):
    rng = np.random.default_rng(seed)
    y = rng.permutation(np.repeat(range(len(counts)), counts))
    centers, widths = (
        rng.normal(size=(len(counts), D)),
        rng.uniform(0.3, 2, size=(len(counts), D)),
    )
    return centers[y] + widths[y] * rng.normal(size=(len(y), D)), y


def test_the_density_at_the_center():
    got = gaussian_log_likelihood(np.zeros(3), np.zeros(3), np.ones(3))
    assert got == pytest.approx(-1.5 * math.log(2 * math.pi)) and type(got) is float


def test_the_density_as_a_product():
    x, m, v = np.array([1.0, -2.0]), np.array([0.5, 1.0]), np.array([4.0, 0.25])
    parts = [
        math.exp(-((a - b) ** 2) / (2 * c)) / math.sqrt(2 * math.pi * c)
        for a, b, c in zip(x, m, v)
    ]
    assert gaussian_log_likelihood(x, m, v) == pytest.approx(
        math.log(parts[0] * parts[1])
    )


def test_what_is_remembered_for_each_class():
    X = np.array([[1.0, 0.0], [3.0, 0.0], [10.0, 5.0], [10.0, 7.0], [10.0, 9.0]])
    shares, means, variances = gaussian_nb_fit(X, np.array([0, 0, 1, 1, 1]))
    assert np.allclose(shares, [0.4, 0.6]) and np.allclose(means, [[2, 0], [10, 7]])
    assert np.allclose(variances, [[1, 0], [0, 8 / 3]], atol=1e-6)


def test_a_variance_is_never_zero_and_the_addition_scales():
    X, y = np.array([[1.0, 0.0], [1.0, 4.0], [1.0, 8.0]]), np.array([0, 0, 1])
    for unit in (1.0, 1e6):
        variances = gaussian_nb_fit(unit * X, y)[2]
        assert np.allclose(
            variances[0, 0] / unit**2, 1e-9 * np.var([0, 4, 8]), rtol=1e-6, atol=0
        )


def test_narrow_and_wide_around_the_same_center():
    got = gaussian_nb_predict(
        np.array([[0.0], [1.0], [3.0], [-9.0]]),
        np.full(2, 0.5),
        np.zeros((2, 1)),
        np.array([[1.0], [16.0]]),
    )
    # The border is at x ** 2 = ln(16) / (1 - 1 / 16), so at 1.72.
    assert got.tolist() == [0, 0, 1, 1]


def test_a_frequent_class_wins_in_doubt():
    means, variances = np.array([[0.0], [2.0]]), np.ones((2, 1))
    assert gaussian_nb_predict(
        np.array([[1.0]]), np.array([0.3, 0.7]), means, variances
    ).tolist() == [1]
    assert gaussian_nb_predict(
        np.array([[1.0]]), np.array([0.5, 0.5]), means, variances
    ).tolist() == [0]


def test_rows_far_away_from_all_classes_still_get_an_answer():
    X = np.array([[1e4, 0.0], [-1e4, 0.0]])
    means = np.array([[-1.0, 0.0], [1.0, 0.0]])
    assert gaussian_nb_predict(X, np.full(2, 0.5), means, np.ones((2, 2))).tolist() == [
        1,
        0,
    ]


def test_it_agrees_with_scikit_learn():
    naive_bayes = pytest.importorskip("sklearn.naive_bayes")
    X, y = rows(0)
    model, ours = naive_bayes.GaussianNB().fit(X, y), gaussian_nb_fit(X, y)
    assert np.allclose(ours[1], model.theta_) and np.allclose(ours[2], model.var_)
    assert np.array_equal(gaussian_nb_predict(X, *ours), model.predict(X))


def test_the_rows_stay_as_they_are():
    X, y = rows(1)
    copies = X.copy(), y.copy()
    gaussian_nb_predict(X, *gaussian_nb_fit(X, y))
    assert np.array_equal(X, copies[0]) and np.array_equal(y, copies[1])
