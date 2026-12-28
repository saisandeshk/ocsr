import numpy as np

from _load import load_solution

mul_backward = load_solution(__file__).mul_backward


def test_each_number_gets_the_other_one():
    grad_a, grad_b = mul_backward(1.0, 5.0, 3.0)
    assert grad_a == 3.0
    assert grad_b == 5.0


def test_the_gradient_from_above_is_multiplied_in():
    grad_a, grad_b = mul_backward(-2.0, 5.0, 3.0)
    assert grad_a == -6.0
    assert grad_b == -10.0


def test_a_factor_of_0_takes_the_gradient_away_from_the_other_only():
    grad_a, grad_b = mul_backward(4.0, 0.0, 3.0)
    assert grad_a == 12.0
    assert grad_b == 0.0


def test_two_arrays_are_multiplied_element_by_element():
    a, b = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[5.0, 6.0], [7.0, 8.0]])
    grad_a, grad_b = mul_backward(np.array([[1.0, 0.0], [0.0, 10.0]]), a, b)
    assert np.array_equal(grad_a, [[5, 0], [0, 80]])
    assert np.array_equal(grad_b, [[1, 0], [0, 40]])


def test_a_stretched_factor_adds_up_products():
    # 1 * 100 + 10 * 200. The sum of the gradients, 11,
    # times any value of the batch is something else.
    batch = np.array([[100.0], [200.0]])
    grad_batch, grad_scale = mul_backward(
        np.array([[1.0], [10.0]]), batch, np.array([3.0])
    )
    assert grad_scale.shape == (1,)
    assert np.array_equal(grad_scale, [2100])
    assert np.array_equal(grad_batch, [[3], [30]])


def test_a_number_times_an_array():
    x = np.array([1.0, 2.0, 3.0])
    grad_x, grad_factor = mul_backward(np.ones(3), x, 4.0)
    assert np.array_equal(grad_x, [4, 4, 4])
    assert np.shape(grad_factor) == ()
    assert grad_factor == 6


def test_both_are_the_measured_slopes():
    rng = np.random.default_rng(0)
    a, b, g = (
        rng.normal(size=(2, 1, 4)),
        rng.normal(size=(3, 1)),
        rng.normal(size=(2, 3, 4)),
    )
    for grad, array in zip(mul_backward(g, a, b), (a, b)):
        assert grad.shape == array.shape
        for i in np.ndindex(array.shape):
            before = (g * (a * b)).sum()
            array[i] += 1.0  # for one factor alone, a product is a straight line
            assert np.isclose((g * (a * b)).sum() - before, grad[i])
            array[i] -= 1.0


def test_the_arrays_stay_as_they_were():
    grad_output, a, b = np.ones((2, 3)), np.full((2, 3), 2.0), np.full(3, 5.0)
    mul_backward(grad_output, a, b)
    assert np.array_equal(grad_output, np.ones((2, 3)))
    assert np.array_equal(a, np.full((2, 3), 2.0))
    assert np.array_equal(b, np.full(3, 5.0))
