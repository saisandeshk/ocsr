import numpy as np

from _load import load_solution

_module = load_solution(__file__)
partial_derivative = _module.partial_derivative
gradient = _module.gradient


def test_a_product_of_two_inputs():
    # The slope along each input is the other one.
    f = lambda x: x[0] * x[1]
    got = partial_derivative(f, np.array([3.0, 5.0]), 0)
    assert np.isclose(got, 5) and isinstance(got, float)
    assert np.isclose(partial_derivative(f, np.array([3.0, 5.0]), 1), 3)


def test_the_gradient_has_one_slope_for_each_input():
    f = lambda x: x[0] ** 2 * x[1] + np.sin(x[2])
    got = gradient(f, np.array([1.5, -2.0, 0.3]))
    assert got.shape == (3,) and np.allclose(got, [-6, 2.25, np.cos(0.3)], rtol=1e-6)


def test_an_input_that_plays_no_part_has_the_slope_zero():
    assert np.allclose(
        gradient(lambda x: x[1] ** 3, np.array([7.0, 2.0, 9.0])), [0, 12, 0]
    )


def test_all_other_inputs_are_held():
    x, seen = np.array([0.1, 0.2, 0.3, 0.4]), []

    def f(z):
        seen.append(np.array(z))
        return np.sum(z)

    partial_derivative(f, x, 2)
    for z in seen:
        assert z.shape == (4,) and np.array_equal(np.delete(z, 2), np.delete(x, 2))
    assert max(z[2] for z in seen) > 0.3 > min(z[2] for z in seen)


def test_a_step_to_both_sides():
    # With a step to one side only, x^2 would give 2x + eps.
    f = lambda x: x[0] ** 2
    assert np.isclose(partial_derivative(f, np.array([1.0]), 0, eps=0.5), 2, rtol=1e-12)
    # For x^3, the step shows: 3x^2 + eps^2.
    assert np.allclose(gradient(lambda x: x[0] ** 3, np.array([1.0]), eps=0.5), [3.25])


def test_a_point_with_whole_numbers():
    f = lambda x: x[0] ** 2 + 3 * x[1]
    assert np.allclose(gradient(f, np.array([4, 1])), [8, 3], rtol=1e-6)


def test_together_the_slopes_tell_what_a_small_change_does():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(5, 5))
    f = lambda x: np.log(np.sum(np.exp(A @ x)))
    x, h = rng.normal(size=5), 1e-4 * rng.normal(size=5)
    assert np.isclose(f(x + h) - f(x), gradient(f, x) @ h, rtol=1e-2)


def test_the_point_is_not_changed():
    x = np.array([1.0, 2.0])
    gradient(lambda z: z[0] * z[1], x)
    assert x.tolist() == [1, 2]
