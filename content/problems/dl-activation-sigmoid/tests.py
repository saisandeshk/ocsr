import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
sigmoid_forward, sigmoid_backward = _module.sigmoid_forward, _module.sigmoid_backward


def test_three_values_by_hand():
    # exp(-log 3) = 1/3, so the sigmoid of log 3 is 1 / (4/3) = 3/4.
    x = np.array([-np.log(3), 0.0, np.log(3)])
    assert np.allclose(sigmoid_forward(x), [0.25, 0.5, 0.75])


def test_the_slope_from_the_output():
    # y (1 - y): 1/4 * 3/4 = 3/16, and 1/4 in the middle.
    got = sigmoid_backward(np.array([1.0, 2.0, -16.0]), np.array([0.25, 0.5, 0.75]))
    assert np.allclose(got, [3 / 16, 0.5, -3])


def test_a_batch_keeps_its_shape():
    x = np.zeros((2, 3, 4))
    assert np.allclose(sigmoid_forward(x), np.full((2, 3, 4), 0.5))
    assert np.allclose(
        sigmoid_backward(np.ones((2, 3, 4)), np.full((2, 3, 4), 0.5)),
        np.full((2, 3, 4), 0.25),
    )


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=3, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-5
    slope = (sigmoid_forward(x + h) - sigmoid_forward(x - h)) / (2 * h)
    assert np.allclose(
        sigmoid_backward(grad_output, sigmoid_forward(x)),
        grad_output * slope,
        atol=1e-9,
    )


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_large_inputs_do_not_overflow(dtype):
    x = np.array([-1000, -100, 0, 100, 1000], dtype=dtype)
    with np.errstate(over="raise", invalid="raise"):
        got = sigmoid_forward(x)
    assert np.allclose(got, [0, 0, 0.5, 1, 1])
    assert got.dtype == dtype


def test_small_results_keep_their_digits():
    # For x far below 0, 1 + exp(x) is 1 and the sigmoid is exp(x).
    x = np.array([-50.0, -600.0])
    assert np.allclose(sigmoid_forward(x) / np.exp(x), 1)


def test_two_opposite_inputs_add_up_to_one():
    x = np.linspace(-8, 8, 33)
    assert np.allclose(sigmoid_forward(x) + sigmoid_forward(-x), 1)


def test_the_arrays_stay_as_they_were():
    x, output = np.array([-1.0, 1.0]), np.array([0.25, 0.75])
    sigmoid_forward(x)
    sigmoid_backward(x, output)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(output, [0.25, 0.75])
