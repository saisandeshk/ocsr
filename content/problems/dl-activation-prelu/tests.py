import numpy as np

from _load import load_solution

_module = load_solution(__file__)
prelu, prelu_backward = _module.prelu, _module.prelu_backward


def test_one_slope_for_all():
    x = np.array([[-2.0, 0.0, 3.0], [1.0, -1.0, -4.0]])
    assert np.allclose(prelu(x, 0.5), [[-1, 0, 3], [1, -0.5, -2]])


def test_one_slope_for_each_channel():
    x = np.array([[-2.0, -2.0, -2.0], [1.0, -1.0, -4.0]])
    assert np.allclose(prelu(x, np.array([0.5, 0.0, 2.0])), [[-1, 0, -4], [1, 0, -8]])


def test_the_gradient_for_the_input():
    x = np.array([[-2.0, 2.0], [1.0, -1.0], [-3.0, -3.0]])
    grad_output = np.array([[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]])
    grad_x, _ = prelu_backward(grad_output, x, np.array([0.1, 0.5]))
    assert np.allclose(grad_x, [[0.1, 1], [2, 1], [0.3, 1.5]])


def test_the_gradient_for_each_slope_is_a_sum_over_the_batch():
    # Channel 0: 1 * -2 + 3 * -3 = -11. Channel 1: 2 * -1 + 3 * -4 = -14.
    x = np.array([[-2.0, 2.0], [1.0, -1.0], [-3.0, -4.0]])
    grad_output = np.array([[1.0, 1.0], [2.0, 2.0], [3.0, 3.0]])
    _, grad_alpha = prelu_backward(grad_output, x, np.array([0.1, 0.5]))
    assert np.allclose(grad_alpha, [-11, -14])
    assert np.shape(grad_alpha) == (2,)


def test_the_gradient_for_a_single_slope_is_a_number():
    x = np.array([[-2.0, 2.0], [1.0, -1.0], [-3.0, -4.0]])
    _, grad_alpha = prelu_backward(np.ones((3, 2)), x, 0.25)
    assert np.shape(grad_alpha) == ()
    assert np.isclose(grad_alpha, -10)


def test_at_zero_the_slope_is_the_one_on_the_left():
    grad_x, _ = prelu_backward(np.ones((1, 2)), np.zeros((1, 2)), np.array([0.1, 0.5]))
    assert np.allclose(grad_x, [[0.1, 0.5]])


def test_both_gradients_are_the_measured_slopes():
    rng = np.random.default_rng(0)
    x, grad_output, alpha = (
        rng.normal(size=(4, 5, 3)),
        rng.normal(size=(4, 5, 3)),
        rng.normal(size=3),
    )
    grad_x, grad_alpha = prelu_backward(grad_output, x, alpha)
    h = 1e-6  # far smaller than any of these inputs, so no step crosses 0
    slope = (prelu(x + h, alpha) - prelu(x - h, alpha)) / (2 * h)
    assert np.allclose(grad_x, grad_output * slope)
    loss = lambda alpha: (grad_output * prelu(x, alpha)).sum()
    want = [
        (loss(alpha + h * one) - loss(alpha - h * one)) / (2 * h) for one in np.eye(3)
    ]
    assert np.shape(grad_alpha) == (3,)
    assert np.allclose(grad_alpha, want)


def test_the_slope_can_be_learned():
    # The targets were made with the slope 0.3.
    x = np.random.default_rng(1).normal(size=(50, 1))
    alpha = np.array([0.9])
    for _ in range(100):
        error = prelu(x, alpha) - prelu(x, 0.3)
        alpha = alpha - 0.02 * prelu_backward(error, x, alpha)[1]
    assert np.allclose(alpha, [0.3])


def test_the_arrays_stay_as_they_were():
    x, alpha, grad_output = (
        np.array([[-1.0, 1.0]]),
        np.array([0.1, 0.2]),
        np.array([[2.0, 3.0]]),
    )
    prelu(x, alpha)
    prelu_backward(grad_output, x, alpha)
    assert np.array_equal(x, [[-1, 1]])
    assert np.array_equal(alpha, [0.1, 0.2])
    assert np.array_equal(grad_output, [[2, 3]])
