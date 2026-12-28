import numpy as np

from _load import load_solution

_module = load_solution(__file__)
unbroadcast, add_backward = _module.unbroadcast, _module.add_backward


def test_two_numbers_get_the_gradient_as_it_is():
    grad_a, grad_b = add_backward(2.5)
    assert np.shape(grad_a) == np.shape(grad_b) == ()
    assert grad_a == 2.5
    assert grad_b == 2.5


def test_two_arrays_of_one_shape_get_it_as_it_is():
    grad_output = np.array([[1.0, -2.0, 0.0], [4.0, 5.0, -6.0]])
    grad_a, grad_b = add_backward(grad_output, (2, 3), (2, 3))
    assert np.array_equal(grad_a, grad_output)
    assert np.array_equal(grad_b, grad_output)


def test_a_bias_gets_the_sum_of_the_rows():
    grad_output = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    grad_batch, grad_bias = add_backward(grad_output, (2, 3), (3,))
    assert np.array_equal(grad_batch, grad_output)
    assert np.array_equal(grad_bias, [5, 7, 9])


def test_a_column_stays_a_column():
    got = unbroadcast(np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]), (2, 1))
    assert got.shape == (2, 1)
    assert np.array_equal(got, [[6], [15]])


def test_a_single_number_that_was_added_to_an_array_gets_the_sum_of_all():
    got = unbroadcast(np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]), ())
    assert np.shape(got) == ()
    assert got == 21


def test_new_axes_in_front_and_an_axis_of_length_1_at_once():
    grad = np.arange(24.0).reshape(2, 3, 4)
    got = unbroadcast(grad, (3, 1))
    # Row j of the input was used for grad[0, j, :] and grad[1, j, :].
    assert got.shape == (3, 1)
    assert np.array_equal(got, [[60], [92], [124]])


def test_an_axis_of_length_1_that_was_not_stretched_stays():
    got = unbroadcast(np.array([[1.0, 2.0, 3.0]]), (1, 3))
    assert got.shape == (1, 3)
    assert np.array_equal(got, [[1, 2, 3]])


def test_both_are_the_measured_slopes():
    rng = np.random.default_rng(0)
    a, b, g = (
        rng.normal(size=(2, 1, 4)),
        rng.normal(size=(3, 1)),
        rng.normal(size=(2, 3, 4)),
    )
    for grad, array in zip(add_backward(g, a.shape, b.shape), (a, b)):
        assert grad.shape == array.shape
        for i in np.ndindex(array.shape):
            before = (g * (a + b)).sum()
            array[i] += (
                1.0  # a sum is a straight line, so a step of 1 measures its slope exactly
            )
            assert np.isclose((g * (a + b)).sum() - before, grad[i])
            array[i] -= 1.0


def test_the_gradient_that_came_in_stays_as_it_was():
    grad_output = np.ones((2, 3))
    add_backward(grad_output, (2, 3), (1, 1))
    assert np.array_equal(grad_output, np.ones((2, 3)))
