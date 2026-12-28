import numpy as np

from _load import load_solution

_module = load_solution(__file__)
forward, backward = _module.mse_loss_forward, _module.mse_loss_backward

X = np.array([[3.0, 5.0, 0.0], [1.0, 1.0, 1.0]])
T = np.array([[2.0, 5.0, 2.0], [1.0, 0.0, 4.0]])  # off by 1, 0, -2 and 0, 1, -3


def test_every_error_is_squared():
    assert np.array_equal(forward(X, T, "none"), [[1, 0, 4], [0, 1, 9]])


def test_the_sum_and_the_mean_over_all_elements():
    assert forward(X, T, "sum") == 15.0
    assert forward(X, T) == forward(X, T, "mean") == 2.5


def test_a_perfect_prediction_has_no_loss_and_no_gradient():
    assert forward(X, X) == 0.0
    assert np.array_equal(backward(X, X), np.zeros((2, 3)))


def test_the_gradient_points_away_from_the_target():
    assert np.array_equal(backward(X, T, "sum"), [[2, 0, -4], [0, 2, -6]])


def test_with_a_mean_the_gradient_is_divided_by_all_six():
    assert np.allclose(backward(X, T), np.array([[2, 0, -4], [0, 2, -6]]) / 6)


def test_the_gradient_from_above_is_multiplied_in():
    assert np.allclose(backward(X, T, "sum", grad_output=0.5), [[1, 0, -2], [0, 1, -3]])
    weights = np.array([[1.0, 1.0, 0.0], [0.0, 10.0, 1.0]])
    assert np.allclose(
        backward(X, T, "none", grad_output=weights), [[2, 0, 0], [0, 20, -6]]
    )


def test_the_gradient_is_the_measured_slope():
    rng = np.random.default_rng(0)
    x, t, h = rng.normal(size=(4, 3)), rng.normal(size=(4, 3)), 1e-5
    for reduction in ("mean", "sum"):
        got = backward(x, t, reduction)
        for i in np.ndindex(x.shape):
            step = np.zeros((4, 3))
            step[i] = h
            slope = (
                forward(x + step, t, reduction) - forward(x - step, t, reduction)
            ) / (2 * h)
            assert np.isclose(got[i], slope)


def test_the_arrays_stay_as_they_were():
    x, t = X.copy(), T.copy()
    forward(x, t)
    backward(x, t)
    assert np.array_equal(x, X)
    assert np.array_equal(t, T)
