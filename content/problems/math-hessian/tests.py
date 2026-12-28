import numpy as np

from _load import load_solution

_module = load_solution(__file__)
hessian_times = _module.hessian_times
hessian = _module.hessian


def waves(x):
    """The gradient of sin(x0) * x1^2 + exp(x1 * x2)."""
    e = np.exp(x[1] * x[2])
    return np.array(
        [np.cos(x[0]) * x[1] ** 2, 2 * np.sin(x[0]) * x[1] + x[2] * e, x[1] * e]
    )


def waves_hessian(x):
    s, c, e = np.sin(x[0]), np.cos(x[0]), np.exp(x[1] * x[2])
    mixed = (1 + x[1] * x[2]) * e
    return np.array(
        [
            [-s * x[1] ** 2, 2 * c * x[1], 0],
            [2 * c * x[1], 2 * s + x[2] ** 2 * e, mixed],
            [0, mixed, x[1] ** 2 * e],
        ]
    )


POINT = np.array([0.7, -0.4, 1.1])


def test_one_input_is_the_second_derivative():
    # x^3 has the slope 3x^2 and the second derivative 6x.
    grad = lambda x: 3 * x**2
    assert np.allclose(
        hessian_times(grad, np.array([2.0]), np.array([1.0])), [12], atol=1e-5
    )
    assert np.allclose(hessian(grad, np.array([2.0])), [[12]], atol=1e-5)


def test_the_product_agrees_with_the_matrix_on_paper():
    for v in np.random.default_rng(0).normal(size=(10, 3)):
        got = hessian_times(waves, POINT, v)
        assert got.shape == (3,) and np.allclose(
            got, waves_hessian(POINT) @ v, atol=1e-5
        )


def test_the_whole_matrix():
    H = hessian(waves, POINT)
    assert H.shape == (3, 3) and np.allclose(H, waves_hessian(POINT), atol=1e-5)


def test_a_product_takes_two_gradients_for_any_number_of_weights():
    calls = []

    def grad(x):
        calls.append(1)
        return x**3

    x, v = np.linspace(0, 1, 1000), np.full(1000, 0.03)
    got = hessian_times(grad, x, v)
    assert len(calls) == 2 and np.allclose(got, 3 * x**2 * v, atol=1e-5)


def test_the_matrix_is_exactly_symmetric():
    for seed in range(5):
        x = np.random.default_rng(seed).normal(size=3)
        H = hessian(waves, x)
        assert np.array_equal(H, H.T), seed


def test_a_step_to_both_sides():
    # For the gradient x^3 and a large step, the result is 3x^2 + eps^2.
    # To one side it would be 3x^2 + 3x eps + eps^2.
    got = hessian_times(lambda x: x**3, np.array([1.0]), np.array([1.0]), eps=0.1)
    assert np.allclose(got, [3.01])
    assert np.allclose(
        hessian(lambda x: x**3, np.array([1.0, 2.0]), eps=0.1), [[3.01, 0], [0, 12.01]]
    )


def test_a_bowl_has_the_same_curvature_everywhere():
    A = np.array([[2.0, -1.0], [-1.0, 5.0]])
    for x in (np.zeros(2), np.array([10.0, -3.0])):
        assert np.allclose(hessian(lambda z: A @ z + 1, x), A, atol=1e-5)


def test_whole_numbers_and_unchanged_inputs():
    x, v = np.array([1, 2]), np.array([0, 1])
    grad = lambda z: np.array([z[1] ** 2, 2 * z[0] * z[1]])
    assert np.allclose(hessian_times(grad, x, v), [4, 2], atol=1e-5)
    hessian(grad, x)
    assert x.tolist() == [1, 2] and v.tolist() == [0, 1]
