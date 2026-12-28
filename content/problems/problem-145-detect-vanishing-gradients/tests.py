import numpy as np

from _load import load_solution

layer_gradients = load_solution(__file__).layer_gradients

plain = (lambda z: z, lambda z: np.ones_like(z))
tanh = (np.tanh, lambda z: 1 - np.tanh(z) ** 2)
relu = (lambda z: np.maximum(z, 0), lambda z: (z > 0).astype(float))


def by_differences(weights, X, grad_out, act, eps=1e-6):
    """The same norms from many small changes of the weights."""

    def loss():
        h = X
        for W in weights:
            h = act(h @ W)
        return np.sum(h * grad_out)

    norms = []
    for W in weights:
        g = np.zeros_like(W)
        for i in np.ndindex(W.shape):
            old = W[i]
            W[i] = old + eps
            up = loss()
            W[i] = old - eps
            g[i] = (up - loss()) / (2 * eps)
            W[i] = old
        norms.append(np.linalg.norm(g))
    return norms


def test_one_layer_by_hand():
    got = layer_gradients(
        [np.array([[5.0]])], np.array([[3.0], [1.0]]), np.array([[2.0], [4.0]]), *plain
    )
    assert np.allclose(got, [3 * 2 + 1 * 4]) and all(type(v) is float for v in got)


def test_two_layers_by_hand():
    # x = 2, weights 3 and 5: the gradient of the first is 5 * 2, that of the second 6.
    got = layer_gradients(
        [np.array([[3.0]]), np.array([[5.0]])],
        np.array([[2.0]]),
        np.array([[1.0]]),
        *plain,
    )
    assert np.allclose(got, [10, 6])


def test_the_slope_is_taken_before_the_activation():
    z = 2.0 * 0.7
    got = layer_gradients(
        [np.array([[0.7]])], np.array([[2.0]]), np.array([[1.0]]), *tanh
    )
    assert np.allclose(got, [2 * (1 - np.tanh(z) ** 2)])


def test_it_agrees_with_small_changes():
    rng = np.random.default_rng(0)
    weights = [rng.normal(size=s) for s in ((4, 5), (5, 3), (3, 6), (6, 2))]
    X, g = rng.normal(size=(7, 4)), rng.normal(size=(7, 2))
    for act, slope in (tanh, plain):
        assert np.allclose(
            layer_gradients(weights, X, g, act, slope),
            by_differences(weights, X, g, act),
            rtol=1e-5,
        )


def test_the_first_layer_comes_first():
    weights = [np.eye(3) * 0.1 for _ in range(5)]
    got = layer_gradients(weights, np.ones((1, 3)), np.ones((1, 3)), *plain)
    # Every gradient is 0.1 ** 4 here: what the input has lost,
    # the way back has not lost yet.
    assert len(got) == 5 and np.allclose(got, 3e-4)
    got = layer_gradients(
        [np.eye(3), np.eye(3) * 0.01], np.ones((1, 3)), np.ones((1, 3)), *plain
    )
    assert np.isclose(got[0], 0.03) and np.isclose(got[1], 3)


def test_sigmoids_lose_the_signal_and_relu_keeps_it():
    rng = np.random.default_rng(1)
    X, g = rng.normal(size=(2, 20, 50))
    s = lambda z: 1 / (1 + np.exp(-z))
    small = [rng.normal(0, 1 / np.sqrt(50), (50, 50)) for _ in range(10)]
    dying = layer_gradients(small, X, g, s, lambda z: s(z) * (1 - s(z)))
    alive = layer_gradients([W * np.sqrt(2) for W in small], X, g, *relu)
    assert dying[0] < 1e-4 * dying[-1] and 0.1 < alive[0] / alive[-1] < 10


def test_nothing_that_was_passed_in_is_changed():
    rng = np.random.default_rng(2)
    weights, X, g = (
        [rng.normal(size=(3, 3)) for _ in range(2)],
        rng.normal(size=(4, 3)),
        rng.normal(size=(4, 3)),
    )
    before = [a.copy() for a in (*weights, X, g)]
    layer_gradients(weights, X, g, *tanh)
    assert all(np.array_equal(a, b) for a, b in zip((*weights, X, g), before))
