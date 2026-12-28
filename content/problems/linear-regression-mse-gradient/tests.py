import numpy as np

from _load import load_solution

mse_gradient = load_solution(__file__).mse_gradient


def some(N, D, K, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, D)),
        rng.normal(size=(K, D)),
        rng.normal(size=K),
        rng.normal(size=(N, K)),
    )


def loss(X, W, b, Y):
    return np.mean((X @ W.T + b - Y) ** 2)


def slopes(f, at, step=1e-6):
    """The derivative of f by each number of an array, from two small steps."""
    out = np.zeros_like(at)
    for i in np.ndindex(at.shape):
        up, down = at.copy(), at.copy()
        up[i] += step
        down[i] -= step
        out[i] = (f(up) - f(down)) / (2 * step)
    return out


def test_one_example_by_hand():
    # 2 * (7 - 5) for the bias, and 3 times that for the weight.
    W, b = mse_gradient(
        np.array([[3.0]]), np.array([[2.0]]), np.array([1.0]), np.array([[5.0]])
    )
    assert np.allclose(W, [[12.0]]) and np.allclose(b, [4.0])


def test_the_mean_over_two_examples():
    W, b = mse_gradient(
        np.array([[1.0], [2.0]]), np.array([[3.0]]), np.array([0.0]), np.zeros((2, 1))
    )
    assert np.allclose(W, [[15.0]]) and np.allclose(b, [9.0])


def test_the_gradients_have_the_shapes_of_the_parameters():
    X, W, b, Y = some(5, 3, 2)
    got_W, got_b = mse_gradient(X, W, b, Y)
    assert got_W.shape == (2, 3) and got_b.shape == (2,)


def test_every_weight_agrees_with_two_small_steps():
    for sizes in ((6, 3, 1), (5, 2, 4), (3, 3, 3)):
        X, W, b, Y = some(*sizes, seed=sum(sizes))
        got_W, got_b = mse_gradient(X, W, b, Y)
        assert np.allclose(got_W, slopes(lambda w: loss(X, w, b, Y), W), atol=1e-6), (
            sizes
        )
        assert np.allclose(got_b, slopes(lambda c: loss(X, W, c, Y), b), atol=1e-6), (
            sizes
        )


def test_without_a_bias_there_is_no_gradient_for_it():
    X, W, _, Y = some(4, 3, 2)
    got_W, got_b = mse_gradient(X, W, None, Y)
    assert got_b is None
    assert np.allclose(got_W, slopes(lambda w: loss(X, w, 0.0, Y), W), atol=1e-6)


def test_at_the_right_answer_nothing_has_to_move():
    X, W, b, _ = some(4, 3, 2)
    got_W, got_b = mse_gradient(X, W, b, X @ W.T + b)
    assert np.allclose(got_W, 0) and np.allclose(got_b, 0)


def test_the_same_examples_twice_change_nothing():
    X, W, b, Y = some(4, 3, 2)
    once, twice = (
        mse_gradient(X, W, b, Y),
        mse_gradient(np.vstack([X, X]), W, b, np.vstack([Y, Y])),
    )
    assert np.allclose(once[0], twice[0]) and np.allclose(once[1], twice[1])


def test_nothing_that_was_passed_in_is_changed():
    before = some(4, 3, 2)
    given = [a.copy() for a in before]
    mse_gradient(*given)
    assert all(np.array_equal(a, b) for a, b in zip(before, given))
