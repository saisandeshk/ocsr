import numpy as np

from _load import load_solution

_module = load_solution(__file__)
softsign, softsign_backward = _module.softsign, _module.softsign_backward


def test_values_by_hand():
    assert np.allclose(
        softsign(np.array([-4.0, -1.0, 0.0, 1.0, 9.0])), [-0.8, -0.5, 0, 0.5, 0.9]
    )


def test_slopes_by_hand():
    # The slope is 1 / (1 + |x|)^2 at x = -4, 0, 1 and 9.
    got = softsign_backward(np.ones(4), np.array([-0.8, 0.0, 0.5, 0.9]))
    assert np.allclose(got, [1 / 25, 1, 1 / 4, 1 / 100])


def test_the_gradient_that_comes_in_is_multiplied():
    assert np.allclose(
        softsign_backward(np.array([8.0, -8.0]), np.array([0.5, -0.5])), [2, -2]
    )


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=3, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-6
    slope = (softsign(x + h) - softsign(x - h)) / (2 * h)
    assert np.allclose(
        softsign_backward(grad_output, softsign(x)), grad_output * slope, atol=1e-8
    )


def test_far_out_there_is_still_a_slope():
    y = softsign(np.array([-1000.0, 1000.0]))
    assert np.allclose(softsign_backward(np.ones(2), y), 1 / 1001**2, rtol=1e-9, atol=0)


def test_a_batch_keeps_its_shape():
    x = np.random.default_rng(2).normal(size=(2, 3, 4))
    assert np.allclose(softsign(x)[1, 2], softsign(x[1, 2]))
    assert softsign_backward(x, softsign(x)).shape == (2, 3, 4)


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-0.5, 0.5]), np.array([2.0, 3.0])
    softsign(x)
    softsign_backward(grad_output, x)
    assert np.array_equal(x, [-0.5, 0.5])
    assert np.array_equal(grad_output, [2, 3])
