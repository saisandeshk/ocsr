import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mish_forward, mish_backward = _module.mish_forward, _module.mish_backward

LOG2 = np.log(2)


def test_values_by_hand():
    # For x = log 2, 1 + exp(x) is 3, and tanh(log 3) = (9 - 1) / (9 + 1) = 4/5.
    # For x = 0 it is 2, and tanh(log 2) = 3/5.
    assert np.allclose(mish_forward(np.array([0.0, LOG2])), [0, LOG2 * 4 / 5])


def test_slopes_by_hand():
    # At 0 only t = 3/5 is left.
    # At log 2: t = 4/5, 1 - t^2 = 9/25, and the sigmoid is 2/3.
    got = mish_backward(np.ones(2), np.array([0.0, LOG2]))
    assert np.allclose(got, [3 / 5, 4 / 5 + LOG2 * 9 / 25 * 2 / 3])


def test_the_gradient_that_comes_in_is_multiplied():
    assert np.allclose(mish_backward(np.array([5.0, -10.0]), np.zeros(2)), [3, -6])


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=3, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-5
    slope = (mish_forward(x + h) - mish_forward(x - h)) / (2 * h)
    assert np.allclose(mish_backward(grad_output, x), grad_output * slope, atol=1e-8)


def test_large_inputs_do_not_overflow():
    x = np.array([-1000.0, 1000.0])
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(mish_forward(x), [0, 1000])
        assert np.allclose(mish_backward(np.ones(2), x), [0, 1])


def test_a_batch_keeps_its_shape():
    x = np.random.default_rng(2).normal(size=(2, 3, 4))
    assert np.allclose(mish_forward(x)[1, 2], mish_forward(x[1, 2]))
    assert mish_backward(x, x).shape == (2, 3, 4)


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    mish_forward(x)
    mish_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
