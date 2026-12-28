import numpy as np

from _load import load_solution

_module = load_solution(__file__)
leaky_relu_forward, leaky_relu_backward = (
    _module.leaky_relu_forward,
    _module.leaky_relu_backward,
)


def test_negative_inputs_are_scaled_down():
    assert np.allclose(
        leaky_relu_forward(np.array([-3.0, -1.0, 0.0, 0.5, 3.0])),
        [-0.03, -0.01, 0, 0.5, 3],
    )


def test_the_gradient_is_scaled_where_the_input_was_negative():
    got = leaky_relu_backward(
        np.array([1.0, -2.0, 1.0, -2.0]), np.array([-3.0, -1.0, 0.5, 3.0])
    )
    assert np.allclose(got, [0.01, -0.02, 1, -2])


def test_the_slope_can_be_chosen():
    x = np.array([-2.0, 2.0])
    assert np.allclose(leaky_relu_forward(x, negative_slope=0.2), [-0.4, 2])
    assert np.allclose(
        leaky_relu_backward(np.array([5.0, 5.0]), x, negative_slope=0.2), [1, 5]
    )


def test_at_zero_the_slope_is_the_one_on_the_left():
    assert np.allclose(
        leaky_relu_backward(np.array([1.0]), np.array([0.0]), negative_slope=0.2), [0.2]
    )


def test_without_a_slope_it_is_a_relu():
    x = np.array([-2.0, 2.0])
    assert np.array_equal(leaky_relu_forward(x, negative_slope=0), [0, 2])
    assert np.array_equal(leaky_relu_backward(np.ones(2), x, negative_slope=0), [0, 1])


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-6  # far smaller than any of these inputs, so no step crosses 0
    slope = (leaky_relu_forward(x + h) - leaky_relu_forward(x - h)) / (2 * h)
    assert np.allclose(leaky_relu_backward(grad_output, x), grad_output * slope)


def test_a_unit_below_zero_finds_its_way_back():
    # One unit with the target 1. A ReLU would stay at -1 for good.
    w = np.array([-1.0])
    for _ in range(300):
        y = leaky_relu_forward(w, negative_slope=0.1)
        w = w - 0.1 * leaky_relu_backward(y - 1, w, negative_slope=0.1)
    assert np.allclose(w, [1], atol=1e-3)


def test_float32_stays_float32():
    x = np.array([-1.0, 1.0], dtype=np.float32)
    assert leaky_relu_forward(x).dtype == np.float32
    assert leaky_relu_backward(x, x).dtype == np.float32


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    leaky_relu_forward(x)
    leaky_relu_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
