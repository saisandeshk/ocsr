import numpy as np

from _load import load_solution

closed_form_linear_regression = load_solution(__file__).closed_form_linear_regression

x = np.array([[1.0], [2.0], [3.0], [4.0]])
LINE = np.array([5.0, 7.0, 9.0, 11.0])


def test_points_on_a_line():
    weight, bias = closed_form_linear_regression(x, LINE)
    assert np.allclose(weight, [[2.0]]) and np.allclose(bias, [3.0])


def test_the_result_has_the_shapes_of_a_linear_layer():
    weight, bias = closed_form_linear_regression(
        np.random.default_rng(0).normal(size=(9, 4)), np.arange(9.0)
    )
    assert weight.shape == (1, 4) and bias.shape == (1,)


def test_points_beside_the_line():
    # The mean of x is 1, that of y is 2. The slope is (-1 * -2 + 1 * 1) / (1 + 1).
    weight, bias = closed_form_linear_regression(
        np.array([[0.0], [1.0], [2.0]]), np.array([0.0, 3.0, 3.0])
    )
    assert np.allclose(weight, [[1.5]]) and np.allclose(bias, [0.5])


def test_the_rest_stands_at_a_right_angle_on_every_feature():
    rng = np.random.default_rng(1)
    X, y = rng.normal(size=(40, 5)) * [1, 10, 100, 0.1, 3], rng.normal(size=40)
    weight, bias = closed_form_linear_regression(X, y)
    rest = y - (X @ weight[0] + bias[0])
    assert np.allclose(X.T @ rest, 0, atol=1e-9) and np.isclose(
        rest.sum(), 0, atol=1e-9
    )


def test_no_other_line_is_better():
    rng = np.random.default_rng(2)
    X, y = rng.normal(size=(30, 3)), rng.normal(size=30)
    weight, bias = closed_form_linear_regression(X, y)
    best = np.sum((X @ weight[0] + bias[0] - y) ** 2)
    for _ in range(50):
        other = weight[0] + rng.normal(size=3) * 0.01, bias[0] + rng.normal() * 0.01
        assert np.sum((X @ other[0] + other[1] - y) ** 2) > best


def test_a_feature_that_is_twice_another():
    weight, bias = closed_form_linear_regression(np.hstack([x, 2 * x]), LINE)
    assert np.allclose(np.hstack([x, 2 * x]) @ weight[0] + bias[0], LINE)
    assert np.allclose(weight, [[0.4, 0.8]]) and np.allclose(bias, [3.0])


def test_fewer_examples_than_weights():
    X, y = np.array([[1.0, 2.0, 2.0]]), np.array([20.0])
    weight, bias = closed_form_linear_regression(X, y)
    # The shortest answer is a multiple of (1, 2, 2, 1), whose square is 10.
    assert np.allclose(weight, [[2.0, 4.0, 4.0]]) and np.allclose(bias, [2.0])


def test_features_of_very_different_size():
    # Squaring them first would lose all the digits that matter.
    t = np.linspace(0, 1, 30)
    X = np.column_stack([1e4 * t, 1e4 * t + 1e-3 * t**2])
    weight, bias = closed_form_linear_regression(X, 1e-3 * t**2)
    assert np.allclose(weight, [[-1.0, 1.0]], atol=1e-4)


def test_the_data_are_left_as_they_were():
    X, y = x.copy(), LINE.copy()
    closed_form_linear_regression(X, y)
    assert np.array_equal(X, x) and np.array_equal(y, LINE)
