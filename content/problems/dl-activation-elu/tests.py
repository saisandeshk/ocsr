import numpy as np

from _load import load_solution

_module = load_solution(__file__)
elu, elu_backward = _module.elu, _module.elu_backward


def test_positive_inputs_pass():
    assert np.array_equal(elu(np.array([0.0, 0.5, 3.0])), [0, 0.5, 3])


def test_negative_inputs_bend_toward_the_floor():
    # exp(-log 2) is 1/2 and exp(-log 4) is 1/4.
    assert np.allclose(
        elu(np.array([-np.log(2), -np.log(4), -50.0])), [-0.5, -0.75, -1]
    )


def test_alpha_sets_the_floor():
    assert np.allclose(
        elu(np.array([-np.log(2), -50.0, 2.0]), alpha=3.0), [-1.5, -3, 2]
    )


def test_the_slope_on_both_sides():
    x = np.array([-np.log(4), -np.log(2), 0.1, 7.0])
    assert np.allclose(
        elu_backward(np.array([1.0, -2.0, 1.0, -2.0]), x), [0.25, -1, 1, -2]
    )
    assert np.allclose(elu_backward(np.ones(4), x, alpha=2.0), [0.5, 1, 1, 1])


def test_at_zero_the_slope_is_the_one_on_the_left():
    assert np.allclose(elu_backward(np.ones(1), np.zeros(1), alpha=2.0), [2])


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=2, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-6
    slope = (elu(x + h, alpha=1.5) - elu(x - h, alpha=1.5)) / (2 * h)
    assert np.allclose(
        elu_backward(grad_output, x, alpha=1.5), grad_output * slope, atol=1e-7
    )


def test_nothing_overflows_on_the_side_that_is_not_used():
    x = np.array([[1000.0, -1000.0], [-1.0, 1e6]])
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(elu(x), [[1000, -1], [np.exp(-1) - 1, 1e6]])
        assert np.allclose(elu_backward(np.ones((2, 2)), x), [[1, 0], [np.exp(-1), 1]])


def test_close_to_zero_the_digits_are_kept():
    # exp(x) - 1 = x + x^2 / 2 + ..., so for such inputs it is x itself.
    x = np.array([-1e-12, -1e-14])
    assert np.allclose(elu(x) / x, 1, rtol=1e-11, atol=0)


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    elu(x)
    elu_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
