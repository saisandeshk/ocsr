import numpy as np

from _load import load_solution

gradients = load_solution(__file__).gradients


def network(D, H, K, seed=0):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=(H, D)),
        rng.normal(size=H),
        rng.normal(size=(K, H)),
        rng.normal(size=K),
    ]


def error(X, Y, W1, b1, W2, b2):
    out = np.maximum(0, X @ W1.T + b1) @ W2.T + b2
    return np.mean(np.sum((out - Y) ** 2, axis=1)) / 2


def by_differences(X, Y, weights, eps=1e-6):
    grads = []
    for w in weights:
        g = np.zeros_like(w)
        for i in np.ndindex(w.shape):
            before = w[i]
            w[i] = before + eps
            above = error(X, Y, *weights)
            w[i] = before - eps
            g[i] = (above - error(X, Y, *weights)) / (2 * eps)
            w[i] = before
        grads.append(g)
    return grads


def test_one_weight_in_each_layer():
    # h = 2 * 3 + 1 = 7, the output is 7 * 0.5 - 1 = 2.5, and the target 2.
    X, Y = np.array([[3.0]]), np.array([[2.0]])
    loss, (gW1, gb1, gW2, gb2) = gradients(
        X, Y, np.array([[2.0]]), np.array([1.0]), np.array([[0.5]]), np.array([-1.0])
    )
    assert np.isclose(loss, 0.125) and isinstance(loss, float)
    assert np.allclose(gW2, [[3.5]]) and np.allclose(gb2, [0.5])
    assert np.allclose(gW1, [[0.75]]) and np.allclose(gb1, [0.25])


def test_every_gradient_has_the_shape_of_its_weights():
    rng = np.random.default_rng(1)
    weights = network(3, 5, 2)
    _, grads = gradients(rng.normal(size=(7, 3)), rng.normal(size=(7, 2)), *weights)
    assert [g.shape for g in grads] == [w.shape for w in weights]


def test_agrees_with_differences():
    rng = np.random.default_rng(2)
    for N, D, H, K in ((6, 3, 5, 2), (4, 4, 4, 4), (9, 1, 6, 1)):
        X, Y, weights = (
            rng.normal(size=(N, D)),
            rng.normal(size=(N, K)),
            network(D, H, K, seed=N),
        )
        loss, grads = gradients(X, Y, *weights)
        assert np.isclose(loss, error(X, Y, *weights))
        for got, want in zip(grads, by_differences(X, Y, weights)):
            assert np.allclose(got, want, atol=1e-7), (N, D, H, K)


def test_a_unit_that_is_cut_off_gets_no_blame():
    X, Y = np.array([[1.0], [2.0]]), np.array([[5.0], [5.0]])
    W1, b1 = np.array([[1.0], [-1.0]]), np.array([0.0, 0.0])
    _, (gW1, gb1, gW2, _) = gradients(
        X, Y, W1, b1, np.array([[1.0, 1.0]]), np.array([0.0])
    )
    assert gW1[1, 0] == 0 and gb1[1] == 0 and gW2[0, 1] == 0 and gW1[0, 0] != 0


def test_exactly_at_the_bend_the_slope_is_zero():
    _, (gW1, gb1, _, _) = gradients(
        np.array([[1.0]]),
        np.array([[3.0]]),
        np.array([[1.0]]),
        np.array([-1.0]),
        np.array([[1.0]]),
        np.array([0.0]),
    )
    assert gW1[0, 0] == 0 and gb1[0] == 0


def test_a_perfect_answer_leaves_nothing_to_blame():
    X, weights = np.random.default_rng(3).normal(size=(5, 2)), network(2, 4, 3)
    W1, b1, W2, b2 = weights
    loss, grads = gradients(X, np.maximum(0, X @ W1.T + b1) @ W2.T + b2, *weights)
    assert np.isclose(loss, 0) and all(np.allclose(g, 0) for g in grads)


def test_nothing_is_changed():
    X, Y, weights = np.ones((2, 2)), np.zeros((2, 1)), network(2, 3, 1)
    before = [w.copy() for w in weights]
    gradients(X, Y, *weights)
    assert np.array_equal(X, np.ones((2, 2))) and all(
        np.array_equal(a, b) for a, b in zip(weights, before)
    )
