import numpy as np

from _load import load_solution

_module = load_solution(__file__)
column_shard = _module.column_shard
column_forward = _module.column_forward
column_backward = _module.column_backward


def some(*shapes, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s) for s in shapes]


def test_each_gpu_gets_columns_beside_each_other():
    W = np.array([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]])
    a, b = column_shard(W, 2)
    assert a.tolist() == [[1, 2], [5, 6], [9, 10]] and b.tolist() == [
        [3, 4],
        [7, 8],
        [11, 12],
    ]


def test_one_gpu_keeps_the_whole_matrix():
    [W] = some((3, 5))
    [only] = column_shard(W, 1)
    assert np.array_equal(only, W)


def test_the_parts_side_by_side_are_the_product():
    X, W = some((4, 3), (3, 12))
    for world in (1, 2, 3, 4, 6, 12):
        parts = column_forward(X, column_shard(W, world))
        assert len(parts) == world and all(p.shape == (4, 12 // world) for p in parts)
        assert np.allclose(np.hstack(parts), X @ W)


def test_the_gradient_of_each_shard_by_hand():
    X, shards = np.array([[1.0, 2.0], [3.0, 4.0]]), [np.zeros((2, 1)), np.zeros((2, 1))]
    grads, _ = column_backward(
        X, shards, [np.array([[1.0], [0.0]]), np.array([[0.0], [10.0]])]
    )
    assert [g.tolist() for g in grads] == [[[1.0], [2.0]], [[30.0], [40.0]]]


def test_the_gradient_of_the_input_is_summed_over_the_gpus():
    X, shards = np.zeros((1, 2)), [np.array([[1.0], [2.0]]), np.array([[10.0], [20.0]])]
    _, X_grad = column_backward(X, shards, [np.array([[1.0]]), np.array([[3.0]])])
    assert np.allclose(X_grad, [[31.0, 62.0]])


def test_the_gradients_agree_with_differences_of_the_loss():
    # The loss is the sum of Y times fixed numbers,
    # so these numbers are its gradient for Y.
    X, W, G = some((2, 3), (3, 4), (2, 4), seed=1)
    grads, X_grad = column_backward(X, column_shard(W, 2), np.split(G, 2, axis=1))
    loss, h = lambda X, W: np.sum(X @ W * G), 1e-6
    for given, got in ((X, X_grad), (W, np.hstack(grads))):
        for i in np.ndindex(given.shape):
            step = np.zeros(given.shape)
            step[i] = h
            up = (
                loss(X + step, W) - loss(X - step, W)
                if given is X
                else loss(X, W + step) - loss(X, W - step)
            )
            assert np.isclose(got[i], up / (2 * h), atol=1e-6)


def test_nothing_that_was_passed_in_is_changed():
    X, W, G = some((2, 3), (3, 4), (2, 4), seed=2)
    before = [X.copy(), W.copy(), G.copy()]
    shards, grads = column_shard(W, 2), np.split(G, 2, axis=1)
    column_forward(X, shards)
    column_backward(X, shards, grads)
    assert all(np.array_equal(a, b) for a, b in zip((X, W, G), before))
