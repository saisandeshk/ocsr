import numpy as np

from _load import load_solution

matmul_backward = load_solution(__file__).matmul_backward


def slope(loss, array, h=1e-5):
    """The derivative of loss() for every element of the array, measured."""
    out = np.empty(array.shape)
    for i in np.ndindex(array.shape):
        old = array[i]
        array[i] = old + h
        up = loss()
        array[i] = old - h
        out[i] = (up - loss()) / (2 * h)
        array[i] = old
    return out


def agrees(a, b, seed):
    """Both gradients have the shapes of their inputs, and are the measured slopes."""
    g = np.random.default_rng(seed).normal(size=(a @ b).shape)
    for grad, array in zip(matmul_backward(g, a, b), (a, b)):
        assert grad.shape == array.shape
        assert np.allclose(grad, slope(lambda: (g * (a @ b)).sum(), array))


def test_a_row_times_a_column():
    # One number comes out, 1 * 4 + 2 * 5 + 3 * 6,
    # so each element gets the one it was multiplied by.
    a, b = np.array([[1.0, 2.0, 3.0]]), np.array([[4.0], [5.0], [6.0]])
    grad_a, grad_b = matmul_backward(np.array([[10.0]]), a, b)
    assert np.array_equal(grad_a, [[40, 50, 60]])
    assert np.array_equal(grad_b, [[10], [20], [30]])


def test_only_what_took_part_gets_a_gradient():
    # Only C[1, 0] has one: row 1 of a and column 0 of b made it.
    a, b = np.arange(6.0).reshape(3, 2), np.arange(8.0).reshape(2, 4)
    grad_output = np.zeros((3, 4))
    grad_output[1, 0] = 1
    grad_a, grad_b = matmul_backward(grad_output, a, b)
    assert np.array_equal(grad_a, [[0, 0], [0, 4], [0, 0]])
    assert np.array_equal(grad_b, [[2, 0, 0, 0], [3, 0, 0, 0]])


def test_square_matrices_do_not_get_mixed_up():
    a, b = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[5.0, 6.0], [7.0, 8.0]])
    grad_a, grad_b = matmul_backward(np.array([[1.0, 0.0], [0.0, 0.0]]), a, b)
    assert np.array_equal(grad_a, [[5, 7], [0, 0]])
    assert np.array_equal(grad_b, [[1, 0], [2, 0]])


def test_both_are_the_measured_slopes():
    rng = np.random.default_rng(0)
    agrees(rng.normal(size=(3, 4)), rng.normal(size=(4, 2)), 1)


def test_a_batch_of_pairs():
    rng = np.random.default_rng(2)
    agrees(rng.normal(size=(5, 3, 4)), rng.normal(size=(5, 4, 2)), 3)


def test_a_weight_that_the_batch_shares():
    rng = np.random.default_rng(4)
    agrees(rng.normal(size=(5, 3, 4)), rng.normal(size=(4, 2)), 5)


def test_a_first_factor_that_the_batch_shares():
    rng = np.random.default_rng(6)
    agrees(rng.normal(size=(3, 4)), rng.normal(size=(2, 5, 4, 2)), 7)


def test_the_arrays_stay_as_they_were():
    grad_output, a, b = np.ones((2, 2)), np.ones((2, 3)), np.ones((3, 2))
    matmul_backward(grad_output, a, b)
    for array in (grad_output, a, b):
        assert np.array_equal(array, np.ones(array.shape))
