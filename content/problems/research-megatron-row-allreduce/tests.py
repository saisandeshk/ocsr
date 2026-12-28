import numpy as np

from _load import load_solution

_module = load_solution(__file__)
row_shard = _module.row_shard
allreduce_sum = _module.allreduce_sum
parallel_mlp = _module.parallel_mlp


def some(n, d, m, seed=0):
    rng = np.random.default_rng(seed)
    return rng.normal(size=(n, d)), rng.normal(size=(d, m)), rng.normal(size=(m, d))


def whole(X, A, B):
    """The block on one GPU, number by number."""
    H = [
        [
            max(0.0, sum(x[i] * A[i, j] for i in range(len(x))))
            for j in range(A.shape[1])
        ]
        for x in X
    ]
    return np.array(
        [
            [sum(h[j] * B[j, k] for j in range(len(h))) for k in range(B.shape[1])]
            for h in H
        ]
    )


def test_each_gpu_gets_rows_below_each_other():
    a, b = row_shard(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]]), 2)
    assert a.tolist() == [[1, 2, 3], [4, 5, 6]] and b.tolist() == [
        [7, 8, 9],
        [10, 11, 12],
    ]


def test_the_sum_over_all_gpus():
    got = allreduce_sum(
        [np.array([[1.0, 2.0]]), np.array([[10.0, 20.0]]), np.array([[100.0, 200.0]])]
    )
    assert np.array_equal(got, [[111.0, 222.0]])


def test_one_gpu_has_the_whole_block():
    X, A, B = some(3, 2, 6)
    assert np.allclose(parallel_mlp(X, [A], [B]), whole(X, A, B))


def test_many_gpus_give_the_same_result():
    X, A, B = some(3, 4, 12, seed=1)
    for world in (2, 3, 4, 6, 12):
        got = parallel_mlp(X, np.split(A, world, axis=1), row_shard(B, world))
        assert got.shape == (3, 4) and np.allclose(got, whole(X, A, B))


def test_the_relu_stands_in_the_middle():
    # Without the ReLU the two numbers would cancel out.
    X, A_shards = np.array([[1.0]]), [np.array([[5.0]]), np.array([[-5.0]])]
    assert np.allclose(
        parallel_mlp(X, A_shards, [np.array([[1.0]]), np.array([[1.0]])]), [[5.0]]
    )


def test_the_order_of_the_gpus_matters_only_for_both_together():
    X, A, B = some(2, 3, 4, seed=2)
    A0, A1 = np.split(A, 2, axis=1)
    B0, B1 = row_shard(B, 2)
    assert np.allclose(parallel_mlp(X, [A1, A0], [B1, B0]), whole(X, A, B))


def test_nothing_that_was_passed_in_is_changed():
    parts = [np.ones((2, 2)), np.ones((2, 2))]
    allreduce_sum(parts)[:] = 7
    assert np.array_equal(parts[0], np.ones((2, 2))) and np.array_equal(
        parts[1], np.ones((2, 2))
    )
    X, A, B = some(2, 3, 4, seed=3)
    before = [X.copy(), A.copy(), B.copy()]
    parallel_mlp(X, np.split(A, 2, axis=1), np.split(B, 2, axis=0))
    assert all(np.array_equal(a, b) for a, b in zip((X, A, B), before))
