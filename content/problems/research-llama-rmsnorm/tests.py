import numpy as np
from solution import backward, forward

rng = np.random.default_rng(0)
X, GAMMA, G = rng.normal(size=(2, 3, 5)), rng.normal(size=5), rng.normal(size=(2, 3, 5))


def small_steps(f, x):
    grad = np.empty_like(x)
    for i in np.ndindex(*x.shape):
        step = np.zeros_like(x)
        step[i] = 1e-6
        grad[i] = (f(x + step) - f(x - step)) / 2e-6
    return grad


def test_the_output_has_size_one():
    y = forward(np.array([3.0, -4.0, 0.0, 0.0]), np.ones(4))
    np.testing.assert_allclose(y, [1.2, -1.6, 0, 0], atol=1e-6)


def test_eps_is_added_under_the_root():
    # The mean of the squares is 1, and the root of 1 + 3 is 2.
    y = forward(np.array([1.0, -1.0, 1.0, 1.0]), np.ones(4), eps=3.0)
    np.testing.assert_allclose(y, [0.5, -0.5, 0.5, 0.5])
    np.testing.assert_array_equal(forward(np.zeros(4), np.ones(4)), np.zeros(4))


def test_every_number_has_a_factor_of_its_own():
    y = forward(np.array([[1.0, 1.0], [-5.0, 5.0]]), np.array([2.0, 10.0]))
    np.testing.assert_allclose(y, [[2, 10], [-2, 10]], atol=1e-4)


def test_the_gradient_for_the_input_agrees_with_small_steps():
    grad_x, _ = backward(G, X, GAMMA)
    np.testing.assert_allclose(
        grad_x, small_steps(lambda x: np.sum(G * forward(x, GAMMA)), X), atol=1e-7
    )


def test_the_gradient_for_the_factors_agrees_with_small_steps():
    _, grad_gamma = backward(G, X, GAMMA)
    assert grad_gamma.shape == (5,)
    np.testing.assert_allclose(
        grad_gamma, small_steps(lambda g: np.sum(G * forward(X, g)), GAMMA), atol=1e-7
    )


def test_a_large_eps_is_part_of_the_derivative():
    grad_x, _ = backward(G, X, GAMMA, eps=0.5)
    want = small_steps(lambda x: np.sum(G * forward(x, GAMMA, 0.5)), X)
    np.testing.assert_allclose(grad_x, want, atol=1e-7)


def test_the_gradient_is_perpendicular_to_the_input():
    grad_x, _ = backward(G, X, GAMMA, eps=0.0)
    np.testing.assert_allclose(np.sum(grad_x * X, axis=-1), 0, atol=1e-12)


def test_a_longer_input_gets_a_smaller_gradient():
    one, _ = backward(G, X, GAMMA, eps=0.0)
    ten, _ = backward(G, 10 * X, GAMMA, eps=0.0)
    np.testing.assert_allclose(ten, one / 10)


def test_a_single_vector_works_as_well():
    grad_x, grad_gamma = backward(G[0, 0], X[0, 0], GAMMA)
    assert grad_x.shape == grad_gamma.shape == (5,)
    np.testing.assert_allclose(grad_x, backward(G, X, GAMMA)[0][0, 0])


def test_nothing_that_is_passed_in_changes():
    before = X.copy(), GAMMA.copy(), G.copy()
    backward(G, X, GAMMA)
    for now, then in zip((X, GAMMA, G), before):
        np.testing.assert_array_equal(now, then)
