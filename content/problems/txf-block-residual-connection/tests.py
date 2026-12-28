import numpy as np

from _load import load_solution

_module = load_solution(__file__)
residual_connection, residual_connection_backward = (
    _module.residual_connection,
    _module.residual_connection_backward,
)
gradient_at_input = _module.gradient_at_input


def _forward(x, weights, residual):
    for W in weights:
        x = residual_connection(x, x @ W.T) if residual else x @ W.T
    return x


def test_the_layer_adds_to_its_input():
    got = residual_connection(np.array([[1.0, 2.0, 3.0]]), np.array([[0.5, -2.0, 0.0]]))
    assert np.array_equal(got, [[1.5, 0, 3]])


def test_a_layer_that_gives_nothing_changes_nothing():
    x = np.random.default_rng(0).normal(size=(2, 5, 8))
    assert np.array_equal(residual_connection(x, np.zeros_like(x)), x)


def test_both_inputs_get_the_whole_gradient():
    grad = np.array([[1.0, -2.0, 3.0]])
    for got in residual_connection_backward(grad):
        assert np.array_equal(got, [[1, -2, 3]])


def test_two_layers_by_hand():
    # Without the way past: 1 * 3 * 2. With it: 1 * (1 + 3) * (1 + 2).
    weights = [np.array([[2.0]]), np.array([[3.0]])]
    assert np.allclose(gradient_at_input(np.array([1.0]), weights, residual=False), [6])
    assert np.allclose(gradient_at_input(np.array([1.0]), weights, residual=True), [12])


def test_no_layers_leave_the_gradient_alone():
    for residual in (False, True):
        assert np.array_equal(
            gradient_at_input(np.array([1.0, 2.0]), [], residual), [1, 2]
        )


def test_the_gradient_agrees_with_small_steps():
    rng = np.random.default_rng(1)
    weights = [rng.normal(size=(4, 4)) for _ in range(3)]
    x, grad_output, h = rng.normal(size=(2, 4)), rng.normal(size=(2, 4)), 1e-6
    for residual in (False, True):
        got = gradient_at_input(grad_output, weights, residual)
        assert got.shape == (2, 4)
        for at in np.ndindex(2, 4):
            step = np.zeros((2, 4))
            step[at] = h
            above, below = (
                _forward(x + step, weights, residual),
                _forward(x - step, weights, residual),
            )
            assert np.isclose(
                got[at], (grad_output * (above - below)).sum() / (2 * h), rtol=1e-5
            )


def test_the_gradient_survives_a_hundred_layers():
    rng = np.random.default_rng(2)
    weights = [rng.normal(0, 0.01, size=(8, 8)) for _ in range(100)]
    grad = rng.normal(size=8)
    plain, past = (
        np.linalg.norm(gradient_at_input(grad, weights, r)) for r in (False, True)
    )
    assert plain < 1e-100
    assert 0.1 < past / np.linalg.norm(grad) < 10


def test_the_arrays_stay_as_they_were():
    x, out, grad = np.array([1.0, 2.0]), np.array([3.0, 4.0]), np.array([1.0, 1.0])
    residual_connection(x, out)
    gradient_at_input(grad, [np.eye(2)] * 3)
    assert np.array_equal(x, [1, 2])
    assert np.array_equal(out, [3, 4])
    assert np.array_equal(grad, [1, 1])
