import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
gelu_forward, gelu_backward = _module.gelu_forward, _module.gelu_backward

# From the tables of the normal distribution:
# a normal number is below 1 with probability 0.8413447461, below 2 with
# 0.9772498681. The bell curve is 0.2419707245 at 1 and 0.0539909665 at 2.
P1, P2, B1, B2 = 0.8413447461, 0.9772498681, 0.2419707245, 0.0539909665


def test_values_from_the_normal_distribution():
    x = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
    assert np.allclose(gelu_forward(x), [-2 * (1 - P2), -(1 - P1), 0, P1, 2 * P2])


def test_slopes_from_the_normal_distribution():
    x = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
    want = [1 - P2 - 2 * B2, 1 - P1 - B1, 0.5, P1 + B1, P2 + 2 * B2]
    assert np.allclose(gelu_backward(np.ones(5), x), want)


def test_the_exact_form_and_not_the_one_with_tanh():
    # The two differ by about 0.0002 at 0.5.
    assert np.allclose(
        gelu_forward(np.array([0.5])),
        0.25 * (1 + math.erf(0.5 / math.sqrt(2))),
        atol=1e-6,
    )


def test_the_gradient_that_comes_in_is_multiplied():
    x = np.array([1.0, 1.0, 0.0])
    assert np.allclose(
        gelu_backward(np.array([2.0, -1.0, 4.0]), x), [2 * (P1 + B1), -(P1 + B1), 2]
    )


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=2, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-5
    slope = (gelu_forward(x + h) - gelu_forward(x - h)) / (2 * h)
    assert np.allclose(gelu_backward(grad_output, x), grad_output * slope, atol=1e-8)


def test_far_from_zero_it_is_a_relu():
    x = np.array([-1000.0, -20.0, 20.0, 1000.0])
    assert np.allclose(gelu_forward(x), [0, 0, 20, 1000])
    assert np.allclose(gelu_backward(np.ones(4), x), [0, 0, 1, 1])


def test_a_batch_keeps_its_shape():
    x = np.random.default_rng(2).normal(size=(2, 3, 4))
    assert gelu_forward(x).shape == (2, 3, 4)
    assert np.allclose(gelu_forward(x)[1, 2], gelu_forward(x[1, 2]))
    assert gelu_backward(x, x).shape == (2, 3, 4)


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-1.0, 1.0]), np.array([2.0, 3.0])
    gelu_forward(x)
    gelu_backward(grad_output, x)
    assert np.array_equal(x, [-1, 1])
    assert np.array_equal(grad_output, [2, 3])
