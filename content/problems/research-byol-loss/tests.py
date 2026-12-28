import numpy as np

from _load import load_solution

mod = load_solution(__file__)
byol_loss, byol_gradients = mod.byol_loss, mod.byol_gradients


def small_steps(f, x):
    """The gradient of f at x from small steps in each entry."""
    grad = np.zeros_like(x)
    for i in np.ndindex(x.shape):
        step = np.zeros_like(x)
        step[i] = 1e-5
        grad[i] = (f(x + step) - f(x - step)) / 2e-5
    return grad


def test_the_loss_goes_from_zero_to_four():
    p, z = np.array([[2.0, 0], [2, 0], [2, 0]]), np.array([[5.0, 0], [0, 1], [-3, 0]])
    for i, want in enumerate((0, 2, 4)):
        assert np.isclose(byol_loss(p[[i]], z[[i]])[0], want)
    assert np.isclose(byol_loss(p, z)[0], 2) and isinstance(byol_loss(p, z)[0], float)


def test_only_directions_count():
    rng = np.random.default_rng(0)
    p, z, size = (
        rng.normal(size=(5, 3)),
        rng.normal(size=(5, 3)),
        rng.uniform(0.1, 9, size=(5, 1)),
    )
    assert np.isclose(byol_loss(p, z)[0], byol_loss(size * p, z / size)[0])


def test_the_gradient_for_the_prediction():
    rng = np.random.default_rng(1)
    p, z = rng.normal(size=(4, 3)), rng.normal(size=(4, 3))
    grad = byol_loss(p, z)[1]
    assert grad.shape == (4, 3) and np.allclose(
        grad, small_steps(lambda p: byol_loss(p, z)[0], p)
    )
    assert np.allclose((grad * p).sum(axis=1), 0)


def some_weights(seed):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(5, 3)),
        rng.normal(size=(3, 3)),
        rng.normal(size=(5, 3)),
        *rng.normal(size=(2, 6, 5)),
    )


def test_both_views_play_both_parts():
    W, Q, T, a, b = some_weights(2)
    loss = byol_gradients(W, Q, T, a, b)[0]
    assert np.isclose(
        loss, byol_loss(a @ W @ Q, b @ T)[0] + byol_loss(b @ W @ Q, a @ T)[0]
    )
    assert np.isclose(loss, byol_gradients(W, Q, T, b, a)[0])


def test_the_gradients_for_both_matrices():
    W, Q, T, a, b = some_weights(3)
    _, dW, dQ = byol_gradients(W, Q, T, a, b)
    assert np.allclose(dW, small_steps(lambda W: byol_gradients(W, Q, T, a, b)[0], W))
    assert np.allclose(dQ, small_steps(lambda Q: byol_gradients(W, Q, T, a, b)[0], Q))


def test_the_target_is_a_constant_even_if_it_is_the_same_matrix():
    W, Q, _, a, b = some_weights(4)
    _, dW, _ = byol_gradients(W, Q, W, a, b)
    fixed = W.copy()
    assert np.allclose(
        dW, small_steps(lambda W: byol_gradients(W, Q, fixed, a, b)[0], W)
    )


def test_only_the_full_method_keeps_pictures_apart():
    ends = [
        mod.train(*choice, steps=600)
        for choice in ((True, True), (False, True), (True, False))
    ]
    assert mod.alike(ends[0][1]) < 0.8 and ends[0][0] > 0.1
    assert mod.alike(ends[1][1]) > 0.99 and mod.alike(ends[2][1]) > 0.99


def test_the_weights_and_views_stay_as_they_were():
    given = some_weights(5)
    before = [x.copy() for x in given]
    byol_gradients(*given)
    assert all(np.array_equal(x, y) for x, y in zip(given, before))
