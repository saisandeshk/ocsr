import numpy as np

from _load import load_solution

_module = load_solution(__file__)
fit_polynomial = _module.fit_polynomial
predict_polynomial = _module.predict_polynomial
many_predictions = _module.many_predictions
bias_variance_decomposition = _module.bias_variance_decomposition


def test_two_models_and_two_points_by_hand():
    # The means are 2 and 5, the truth is 2 and 4.
    # The deviations are 1 and 1, and 2 and 2.
    got = bias_variance_decomposition(
        np.array([[1.0, 7.0], [3.0, 3.0]]), np.array([2.0, 4.0])
    )
    assert np.allclose(got, (0.5, 2.5, 3)) and all(type(v) is float for v in got)


def test_models_that_agree_have_only_bias():
    got = bias_variance_decomposition(np.full((4, 3), 5.0), np.array([5.0, 6.0, 7.0]))
    assert np.allclose(got, (5 / 3, 0, 5 / 3))


def test_the_sum_is_the_whole_squared_error():
    rng = np.random.default_rng(0)
    for R, M in ((3, 8), (8, 3), (5, 5)):
        p, t = rng.normal(size=(R, M)), rng.normal(size=M)
        assert np.isclose(
            bias_variance_decomposition(p, t)[2], np.mean((p - t) ** 2)
        ), (R, M)


def test_without_noise_all_models_are_the_same():
    x, new = np.linspace(-1, 1, 6), np.array([-2.0, 0.3, 5.0])
    p = many_predictions(
        lambda x: x**2 - x, x, 0.0, 2, new, 4, np.random.default_rng(0)
    )
    assert p.shape == (4, 3) and np.allclose(p, new**2 - new)


def test_each_row_is_fitted_to_its_own_noise():
    x, new = np.linspace(0, 1, 7), np.array([0.2, 0.9])
    p = many_predictions(np.exp, x, 0.5, 1, new, 3, np.random.default_rng(5))
    Y = np.exp(x) + 0.5 * np.random.default_rng(5).normal(size=(3, 7))
    want = [np.polyval(np.polyfit(x, y, 1), new) for y in Y]
    assert np.allclose(p, want)


def test_a_higher_degree_trades_bias_for_variance():
    truth, x = lambda x: np.sin(5 * x), np.linspace(0, 1, 15)
    got = []
    for degree in (0, 2, 4, 8):
        p = many_predictions(truth, x, 0.3, degree, x, 400, np.random.default_rng(1))
        got.append(bias_variance_decomposition(p, truth(x)))
    bias, variance, _ = zip(*got)
    assert list(bias) == sorted(bias, reverse=True) and list(variance) == sorted(
        variance
    )
    # At the training points, the variance is noise^2 times coefficients per point.
    assert np.allclose(variance, [0.09 * (d + 1) / 15 for d in (0, 2, 4, 8)], rtol=0.15)


def test_the_inputs_stay_as_they_were():
    p, t = np.array([[1.0, 2.0], [3.0, 5.0]]), np.array([0.0, 1.0])
    bias_variance_decomposition(p, t)
    assert p.tolist() == [[1, 2], [3, 5]] and t.tolist() == [0, 1]
