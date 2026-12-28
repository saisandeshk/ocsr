import numpy as np

from _load import load_solution

_module = load_solution(__file__)
relu_forward, relu_backward = _module.relu_forward, _module.relu_backward


def test_negative_inputs_become_zero():
    assert np.array_equal(
        relu_forward(np.array([-2.0, -0.5, 0.0, 0.5, 2.0])), [0, 0, 0, 0.5, 2]
    )


def test_gradients_pass_where_the_input_was_positive():
    x = np.array([-1.0, 2.0, -3.0, 4.0])
    assert np.array_equal(
        relu_backward(np.array([10.0, 20.0, 30.0, 40.0]), x), [0, 20, 0, 40]
    )


def test_a_negative_gradient_passes_as_well():
    x = np.array([1.0, 1.0, -1.0])
    assert np.array_equal(relu_backward(np.array([5.0, -3.0, -3.0]), x), [5, -3, 0])


def test_the_slope_at_zero_is_zero():
    assert np.array_equal(relu_backward(np.array([7.0]), np.array([0.0])), [0])


def test_a_batch_keeps_its_shape():
    x = np.array([[[1.0, -1.0], [-2.0, 2.0], [0.5, 0.0]]])
    assert np.array_equal(relu_forward(x), [[[1, 0], [0, 2], [0.5, 0]]])
    assert np.array_equal(
        relu_backward(np.full((1, 3, 2), 3.0), x), [[[3, 0], [0, 3], [3, 0]]]
    )


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-6  # far smaller than any of these inputs, so no step crosses 0
    slope = (relu_forward(x + h) - relu_forward(x - h)) / (2 * h)
    assert np.allclose(relu_backward(grad_output, x), grad_output * slope)


def test_float32_stays_float32():
    x = np.array([-1.0, 1.0], dtype=np.float32)
    assert relu_forward(x).dtype == np.float32
    assert relu_backward(x, x).dtype == np.float32


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    relu_forward(x)
    relu_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
