import numpy as np

from _load import load_solution

bce_gradient = load_solution(__file__).bce_gradient


def probabilities(X, w, b):
    return 1 / (1 + np.exp(-(X @ w.T + b)))


def loss(X, w, b, y):
    p = probabilities(X, w, b)
    return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))


def some(N, D, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, D)),
        rng.normal(size=(1, D)),
        rng.normal(size=1),
        rng.integers(0, 2, (N, 1)) * 1.0,
    )


def test_two_examples_by_hand():
    w, b = bce_gradient(
        np.array([[4.0], [1.0]]), np.array([[0.5], [0.5]]), np.array([[1.0], [0.0]])
    )
    assert np.allclose(w, [[(-0.5 * 4 + 0.5 * 1) / 2]]) and np.allclose(b, [0.0])


def test_the_gradients_have_the_shapes_of_the_parameters():
    X, w, b, y = some(6, 4)
    got_w, got_b = bce_gradient(X, probabilities(X, w, b), y)
    assert got_w.shape == (1, 4) and got_b.shape == (1,)


def test_every_weight_agrees_with_two_small_steps():
    X, w, b, y = some(12, 3, seed=1)
    got_w, got_b = bce_gradient(X, probabilities(X, w, b), y)
    for d in range(3):
        step = np.zeros((1, 3))
        step[0, d] = 1e-6
        assert np.isclose(
            got_w[0, d],
            (loss(X, w + step, b, y) - loss(X, w - step, b, y)) / 2e-6,
            atol=1e-6,
        )
    assert np.isclose(
        got_b[0], (loss(X, w, b + 1e-6, y) - loss(X, w, b - 1e-6, y)) / 2e-6, atol=1e-6
    )


def test_sure_and_right_needs_no_change():
    y = np.array([[1.0], [0.0]])
    with np.errstate(all="raise"):
        w, b = bce_gradient(np.array([[2.0], [5.0]]), y, y)
    assert np.allclose(w, 0) and np.allclose(b, 0)


def test_sure_and_wrong_pulls_with_full_force():
    with np.errstate(all="raise"):
        w, b = bce_gradient(np.array([[2.0]]), np.array([[0.0]]), np.array([[1.0]]))
    assert np.allclose(w, [[-2.0]]) and np.allclose(b, [-1.0])


def test_the_same_examples_twice_change_nothing():
    X, w, b, y = some(5, 2, seed=2)
    p = probabilities(X, w, b)
    once, twice = (
        bce_gradient(X, p, y),
        bce_gradient(np.vstack([X, X]), np.vstack([p, p]), np.vstack([y, y])),
    )
    assert np.allclose(once[0], twice[0]) and np.allclose(once[1], twice[1])


def test_nothing_that_was_passed_in_is_changed():
    X, w, b, y = some(4, 2, seed=3)
    p = probabilities(X, w, b)
    before = X.copy(), p.copy(), y.copy()
    bce_gradient(X, p, y)
    assert all(np.array_equal(a, c) for a, c in zip(before, (X, p, y)))
