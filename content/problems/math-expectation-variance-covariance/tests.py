import numpy as np

from _load import load_solution

_module = load_solution(__file__)
expectation = _module.expectation
variance = _module.variance
covariance = _module.covariance
correlation = _module.correlation


def test_a_fair_die():
    die, p = np.arange(1, 7), np.full(6, 1 / 6)
    assert np.isclose(expectation(die, p), 3.5) and np.isclose(
        variance(die, p), 35 / 12
    )


def test_likely_values_count_more():
    values, p = np.array([0.0, 10.0]), np.array([0.9, 0.1])
    assert np.isclose(expectation(values, p), 1) and np.isclose(variance(values, p), 9)


def test_a_certain_value_has_no_variance():
    assert (
        expectation(np.array([7.0]), np.array([1.0])) == 7
        and variance(np.array([7.0]), np.array([1.0])) == 0
    )


def test_covariance_by_hand():
    # Distances: -1, 0, 1 and -3, 1, 2.
    x, y = np.array([1.0, 2.0, 3.0]), np.array([0.0, 4.0, 5.0])
    assert np.isclose(covariance(x, y), 5 / 3) and np.isclose(
        covariance(x, y, ddof=1), 5 / 2
    )
    assert np.isclose(covariance(x, -y), -5 / 3)


def test_agrees_with_numpy():
    x, y = np.random.default_rng(0).normal(size=(2, 30)) + 5
    for ddof in (0, 1):
        assert np.isclose(covariance(x, y, ddof=ddof), np.cov(x, y, ddof=ddof)[0, 1])
    assert np.isclose(correlation(x, y), np.corrcoef(x, y)[0, 1])


def test_points_on_a_line_have_the_correlation_one():
    x = np.array([3.0, -1.0, 4.0, 1.5])
    assert np.isclose(correlation(x, 100 * x + 7), 1) and np.isclose(
        correlation(x, 2 - 0.01 * x), -1
    )


def test_another_unit_changes_only_the_covariance():
    celsius, sold = (
        np.array([14.0, 19.0, 23.0, 30.0]),
        np.array([20.0, 35.0, 40.0, 65.0]),
    )
    fahrenheit = celsius * 1.8 + 32
    assert np.isclose(covariance(fahrenheit, sold), 1.8 * covariance(celsius, sold))
    assert np.isclose(correlation(fahrenheit, sold), correlation(celsius, sold))


def test_a_curve_that_the_correlation_does_not_see():
    x = np.array([-2, -1, 0, 1, 2])
    assert np.isclose(correlation(x, x**2), 0)


def test_plain_floats_and_unchanged_arrays():
    x, y = np.array([1, 2, 4]), np.array([3, 3, 9])
    got = [
        expectation(x, np.array([0.5, 0.25, 0.25])),
        covariance(x, y),
        correlation(x, y),
    ]
    assert all(type(v) is float for v in got)
    assert x.tolist() == [1, 2, 4] and y.tolist() == [3, 3, 9]
