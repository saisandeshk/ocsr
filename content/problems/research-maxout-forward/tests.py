import numpy as np

from _load import load_solution

_module = load_solution(__file__)
maxout_forward, maxout_backward = _module.maxout_forward, _module.maxout_backward


def some(N=5, D=3, out=2, k=4, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(N, D)),
        rng.normal(size=(out * k, D)),
        rng.normal(size=out * k),
        k,
    )


def test_a_line_and_zero_are_relu():
    x = np.array([[-2.0], [0.5], [3.0]])
    assert np.allclose(
        maxout_forward(x, np.array([[1.0], [0.0]]), np.zeros(2), 2), [[0], [0.5], [3]]
    )


def test_the_first_rows_belong_to_the_first_unit():
    # Unit 0 has the constant lines 1, 5, 2, and unit 1 has 9, 0, 7.
    b = np.array([1.0, 5, 2, 9, 0, 7])
    assert np.allclose(
        maxout_forward(np.ones((2, 1)), np.zeros((6, 1)), b, 3), [[5, 9], [5, 9]]
    )


def test_the_forward_pass_agrees_with_plain_loops():
    x, W, b, k = some()
    got = maxout_forward(x, W, b, k)
    want = [
        [max(W[u * k + j] @ row + b[u * k + j] for j in range(k)) for u in range(2)]
        for row in x
    ]
    assert got.shape == (5, 2) and np.allclose(got, want)


def test_one_line_per_unit_is_a_linear_layer():
    x, W, b, _ = some(out=3, k=1)
    grad = np.random.default_rng(1).normal(size=(5, 3))
    assert np.allclose(maxout_forward(x, W, b, 1), x @ W.T + b)
    for got, want in zip(
        maxout_backward(x, W, b, 1, grad), (grad @ W, grad.T @ x, grad.sum(axis=0))
    ):
        assert np.allclose(got, want)


def test_only_the_winning_line_gets_a_gradient():
    # The absolute value: at -2 the second line wins, at 3 and at 1 the first one.
    x, W = np.array([[-2.0], [3.0], [1.0]]), np.array([[1.0], [-1.0]])
    grad_x, grad_W, grad_b = maxout_backward(
        x, W, np.zeros(2), 2, np.array([[1.0], [10.0], [100.0]])
    )
    assert np.allclose(grad_x, [[-1], [10], [100]])
    assert np.allclose(grad_W, [[130], [-2]]) and np.allclose(grad_b, [110, 1])


def test_the_first_of_equal_lines_takes_it_all():
    x, W = np.array([[1.0]]), np.array([[0.0], [2.0], [2.0]])
    grad_x, grad_W, grad_b = maxout_backward(x, W, np.zeros(3), 3, np.array([[5.0]]))
    assert (
        np.allclose(grad_b, [0, 5, 0])
        and np.allclose(grad_W, [[0], [5], [0]])
        and np.allclose(grad_x, [[10]])
    )


def test_the_gradients_agree_with_small_differences():
    x, W, b, k = some(seed=2)
    c = np.random.default_rng(3).normal(size=(5, 2))
    grads = maxout_backward(x, W, b, k, c)
    parts = [x, W, b]
    for which, grad in enumerate(grads):
        assert grad.shape == parts[which].shape
        for index in np.ndindex(grad.shape):
            step = np.zeros(grad.shape)
            step[index] = 1e-6
            up, down = (
                maxout_forward(
                    *[p + s * step if i == which else p for i, p in enumerate(parts)], k
                )
                for s in (1, -1)
            )
            assert np.isclose(grad[index], ((up - down) * c).sum() / 2e-6, atol=1e-6)


def test_what_is_passed_in_stays():
    x, W, b, k = some(seed=4)
    grad = np.ones((5, 2))
    before = [a.copy() for a in (x, W, b, grad)]
    maxout_forward(x, W, b, k)
    maxout_backward(x, W, b, k, grad)
    assert all(np.array_equal(old, new) for old, new in zip(before, (x, W, b, grad)))
