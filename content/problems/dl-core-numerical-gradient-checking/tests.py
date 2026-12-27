import numpy as np

from _load import load_solution

_module = load_solution(__file__)
numerical_gradient, relative_error, gradient_check = (
    _module.numerical_gradient,
    _module.relative_error,
    _module.gradient_check,
)


def test_the_slope_of_a_square_at_3():
    got = numerical_gradient(lambda x: x**2, 3.0)
    assert np.shape(got) == ()
    assert np.isclose(got, 6.0, atol=1e-8)


def test_the_step_goes_to_both_sides():
    # For x^2, a step to one side is off by eps, and a step to both sides is exact.
    assert np.isclose(numerical_gradient(lambda x: x**2, 3.0, eps=0.1), 6.0, atol=1e-9)
    # For x^3 the error is eps^2.
    assert np.isclose(numerical_gradient(lambda x: x**3, 1.0, eps=0.1), 3.01, atol=1e-9)


def test_every_element_gets_a_slope_of_its_own():
    weights = np.array([[1.0, -2.0, 0.5], [3.0, 0.0, 4.0]])
    got = numerical_gradient(lambda x: (weights * x).sum(), np.ones((2, 3)))
    assert got.shape == (2, 3)
    assert np.allclose(got, weights)


def test_x_stays_as_it_was():
    x = np.array([1.0, 2.0])
    numerical_gradient(lambda v: (v**2).sum(), x)
    assert np.array_equal(x, [1.0, 2.0])


def test_whole_numbers_can_be_measured_too():
    x = np.array([1, -2, 3])
    assert np.allclose(numerical_gradient(lambda v: (v**2).sum(), x), [2, -4, 6])
    assert np.array_equal(x, [1, -2, 3])


def test_the_error_is_relative_to_the_larger_one():
    assert relative_error(5.0, 5.0) == 0.0
    assert np.isclose(relative_error(11.0, 10.0), 1 / 11)
    assert np.isclose(relative_error(0.00011, 0.0001), 1 / 11)
    assert np.isclose(relative_error(1.0, -1.0), 2.0)


def test_the_error_of_arrays_is_one_number():
    # The difference is (3, 4), of length 5. The longer gradient has the length 10.
    got = relative_error(np.array([6.0, 8.0]), np.array([3.0, 4.0]))
    assert np.shape(got) == ()
    assert np.isclose(got, 0.5)


def test_two_gradients_of_0_are_equal():
    assert relative_error(0.0, 0.0) == 0.0
    assert relative_error(np.zeros(3), np.zeros(3)) == 0.0


def test_a_right_gradient_passes_and_a_wrong_one_does_not():
    x = np.random.default_rng(0).normal(size=(3, 2))
    f = lambda v: np.tanh(v).sum()
    assert gradient_check(f, x, 1 - np.tanh(x) ** 2) is True
    assert gradient_check(f, x, 1 - np.tanh(x)) is False


def test_one_wrong_element_among_many_is_found():
    x = np.random.default_rng(1).normal(size=100)
    grad = np.cos(x)
    assert gradient_check(lambda v: np.sin(v).sum(), x, grad) is True
    grad[37] *= 1.01
    assert gradient_check(lambda v: np.sin(v).sum(), x, grad) is False
