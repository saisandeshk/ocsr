import numpy as np

from _load import load_solution

_module = load_solution(__file__)
swish_forward, swish_backward = _module.swish_forward, _module.swish_backward

LOG3 = np.log(3)  # the sigmoid of log 3 is 3/4, and that of -log 3 is 1/4


def test_values_by_hand():
    x = np.array([-LOG3, 0.0, LOG3])
    assert np.allclose(swish_forward(x), [-LOG3 / 4, 0, LOG3 * 3 / 4])


def test_slopes_by_hand():
    # The direct way brings 3/4 and the way through the gate log 3 * 3/16.
    x = np.array([-LOG3, 0.0, LOG3])
    want = [1 / 4 - LOG3 * 3 / 16, 1 / 2, 3 / 4 + LOG3 * 3 / 16]
    assert np.allclose(swish_backward(np.ones(3), x), want)


def test_the_gradient_that_comes_in_is_multiplied():
    assert np.allclose(swish_backward(np.array([4.0, -2.0]), np.zeros(2)), [2, -1])


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=3, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-5
    slope = (swish_forward(x + h) - swish_forward(x - h)) / (2 * h)
    assert np.allclose(swish_backward(grad_output, x), grad_output * slope, atol=1e-8)


def test_at_its_lowest_point_the_two_ways_cancel():
    # There, 1 + x (1 - sigmoid(x)) = 0, which has the solution x = -1.27846.
    x = np.array([-1.2784645427610738])
    assert np.allclose(swish_backward(np.ones(1), x), [0])
    assert np.allclose(swish_forward(x), x + 1)


def test_large_inputs_do_not_overflow():
    x = np.array([-1000.0, 1000.0])
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(swish_forward(x), [0, 1000])
        assert np.allclose(swish_backward(np.ones(2), x), [0, 1])


def test_a_batch_keeps_its_shape():
    x = np.random.default_rng(2).normal(size=(2, 3, 4))
    assert np.allclose(swish_forward(x)[1, 2], swish_forward(x[1, 2]))
    assert swish_backward(x, x).shape == (2, 3, 4)


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    swish_forward(x)
    swish_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
