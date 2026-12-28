import numpy as np

from _load import load_solution

_module = load_solution(__file__)
hardtanh, hardtanh_backward = _module.hardtanh, _module.hardtanh_backward


def test_between_the_limits_nothing_changes():
    x = np.array([-0.9, -0.1, 0.0, 0.5])
    assert np.array_equal(hardtanh(x), x)


def test_outside_it_stops_at_the_limits():
    assert np.array_equal(hardtanh(np.array([-100.0, -1.0, 1.0, 1.5])), [-1, -1, 1, 1])


def test_gradients_pass_only_between_the_limits():
    x = np.array([-7.0, -0.5, 0.25, 7.0])
    assert np.array_equal(
        hardtanh_backward(np.array([9.0, -1.0, 2.0, 9.0]), x), [0, -1, 2, 0]
    )


def test_the_input_decides_and_not_the_gradient():
    assert np.array_equal(
        hardtanh_backward(np.array([50.0, 0.5]), np.array([0.5, 50.0])), [50, 0]
    )


def test_at_the_limits_the_slope_is_zero():
    assert np.array_equal(hardtanh_backward(np.ones(2), np.array([-1.0, 1.0])), [0, 0])


def test_other_limits_make_a_relu6():
    x = np.array([-1.0, 0.5, 5.9, 8.0])
    assert np.array_equal(hardtanh(x, 0, 6), [0, 0.5, 5.9, 6])
    assert np.array_equal(
        hardtanh_backward(np.ones(4), x, min_val=0, max_val=6), [0, 1, 1, 0]
    )


def test_the_gradient_is_the_measured_slope():
    x = np.random.default_rng(0).normal(scale=2, size=(4, 5))
    grad_output = np.random.default_rng(1).normal(size=(4, 5))
    h = 1e-6  # none of these inputs is that close to a limit
    slope = (hardtanh(x + h) - hardtanh(x - h)) / (2 * h)
    assert np.allclose(hardtanh_backward(grad_output, x), grad_output * slope)


def test_float32_stays_float32():
    x = np.array([-2.0, 0.5], dtype=np.float32)
    assert hardtanh(x).dtype == np.float32
    assert hardtanh_backward(x, x).dtype == np.float32


def test_the_arrays_stay_as_they_were():
    x, grad_output = np.array([-3.0, 3.0]), np.array([2.0, 3.0])
    hardtanh(x)
    hardtanh_backward(grad_output, x)
    assert np.array_equal(x, [-3, 3])
    assert np.array_equal(grad_output, [2, 3])
