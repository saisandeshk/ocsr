import numpy as np

from _load import load_solution

_module = load_solution(__file__)
linear_backward = _module.linear_backward


def forward(x, weight, bias):
    return x @ weight.T + bias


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


def test_one_item_by_hand():
    # The weight gets grad_output times x, as an outer product.
    # x gets 1 * (1, 0, -1) + 2 * (0.5, 0.5, 0.5).
    x = np.array([[0.5, -1.0, 2.0]])
    weight = np.array([[1.0, 0.0, -1.0], [0.5, 0.5, 0.5]])
    grad_x, grad_weight, grad_bias = linear_backward(np.array([[1.0, 2.0]]), x, weight)
    assert np.allclose(grad_x, [[2, 1, 0]])
    assert np.allclose(grad_weight, [[0.5, -1, 2], [1, -2, 4]])
    assert np.allclose(grad_bias, [1, 2])


def test_the_items_of_a_batch_are_added_up():
    grad_output = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    x = np.array([[1.0], [10.0], [100.0]])
    _, grad_weight, grad_bias = linear_backward(grad_output, x, np.ones((2, 1)))
    assert np.allclose(grad_weight, [[531], [642]])
    assert np.allclose(grad_bias, [9, 12])


def test_the_gradient_for_x_keeps_the_items_apart():
    grad_output = np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]])
    weight = np.array([[1.0, 2.0, 3.0, 4.0], [5.0, 6.0, 7.0, 8.0]])
    grad_x, _, _ = linear_backward(grad_output, np.ones((3, 4)), weight)
    assert np.allclose(grad_x, [[0, 0, 0, 0], [1, 2, 3, 4], [5, 6, 7, 8]])


def test_a_square_layer_is_not_turned():
    x, weight = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[0.0, 1.0], [0.0, 0.0]])
    grad_x, grad_weight, _ = linear_backward(
        np.array([[1.0, 0.0], [1.0, 0.0]]), x, weight
    )
    assert np.allclose(grad_x, [[0, 1], [0, 1]])
    assert np.allclose(grad_weight, [[4, 6], [0, 0]])


def test_all_three_are_the_measured_slopes():
    rng = np.random.default_rng(0)
    x, weight, bias, g = (
        rng.normal(size=(4, 3)),
        rng.normal(size=(2, 3)),
        rng.normal(size=2),
        rng.normal(size=(4, 2)),
    )
    loss = lambda: (g * forward(x, weight, bias)).sum()
    got = linear_backward(g, x, weight)
    for grad, array in zip(got, (x, weight, bias)):
        assert grad.shape == array.shape
        assert np.allclose(grad, slope(loss, array))


def test_a_batch_of_sentences():
    rng = np.random.default_rng(1)
    x, weight, bias = (
        rng.normal(size=(2, 5, 3)),
        rng.normal(size=(4, 3)),
        rng.normal(size=4),
    )
    g = rng.normal(size=(2, 5, 4))
    loss = lambda: (g * forward(x, weight, bias)).sum()
    got = linear_backward(g, x, weight)
    for grad, array in zip(got, (x, weight, bias)):
        assert grad.shape == array.shape
        assert np.allclose(grad, slope(loss, array))


def test_the_arrays_stay_as_they_were():
    grad_output, x, weight = np.ones((2, 2)), np.ones((2, 3)), np.ones((2, 3))
    linear_backward(grad_output, x, weight)
    assert np.array_equal(grad_output, np.ones((2, 2)))
    assert np.array_equal(x, np.ones((2, 3)))
    assert np.array_equal(weight, np.ones((2, 3)))
