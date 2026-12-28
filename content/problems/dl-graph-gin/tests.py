import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gather, gin_layer = mod.gather, mod.gin_layer


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.4, 1).astype(float)
    return A + A.T


def test_three_ways_on_a_chain():
    A = np.array([[0.0, 1, 0], [1, 0, 1], [0, 1, 0]])
    X = np.array([[1.0, -6.0], [3.0, 5.0], [2.0, -4.0]])
    assert np.allclose(gather(X, A, "sum"), [[3, 5], [3, -10], [3, 5]])
    assert np.allclose(gather(X, A, "mean"), [[3, 5], [1.5, -5], [3, 5]])
    assert np.allclose(gather(X, A, "max"), [[3, 5], [2, -4], [3, 5]])


def test_a_node_without_neighbors_gathers_zeros():
    A = np.zeros((3, 3))
    A[0, 1] = A[1, 0] = 1
    X = np.array([[-1.0], [-2.0], [9.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for how in ("sum", "mean", "max"):
            assert np.array_equal(gather(X, A, how), [[-2], [-1], [0]])


def test_each_way_agrees_with_a_loop_over_the_nodes():
    X, A = np.random.default_rng(0).normal(size=(10, 3)), some_graph(10, 1)
    A[4, :] = A[:, 4] = 0
    for how, f in (("sum", np.sum), ("mean", np.mean), ("max", np.max)):
        got = gather(X, A, how)
        for i in range(10):
            near = X[A[i] > 0]
            assert np.allclose(got[i], f(near, axis=0) if len(near) else 0)


def test_a_layer_by_hand():
    A = np.array([[0.0, 1], [1, 0]])
    X = np.array([[1.0, 0.0], [0.0, 1.0]])
    W1, W2 = np.array([[1.0, -1.0], [2.0, 1.0]]), np.array([[1.0], [10.0]])
    # Node 0: (1.5, 1) @ W1 = (3.5, -0.5), the ReLU cuts the second.
    # Node 1: (1, 1.5) @ W1 = (4, 0.5).
    assert np.allclose(gin_layer(X, A, W1, W2, 0.5), [[3.5], [9]])


def test_epsilon_tells_the_node_from_its_neighbor():
    A = np.array([[0.0, 1], [1, 0]])
    X, rng = np.eye(2), np.random.default_rng(2)
    W1, W2 = np.abs(rng.normal(size=(2, 4))), rng.normal(size=(4, 3))
    same, other = gin_layer(X, A, W1, W2, 0.0), gin_layer(X, A, W1, W2, 0.5)
    assert np.allclose(same[0], same[1]) and not np.allclose(other[0], other[1])


def test_the_layer_counts_neighbors():
    # Two stars: a center with one neighbor, and one with three.
    # All nodes look the same.
    A = np.zeros((6, 6))
    A[0, 1] = A[1, 0] = 1
    A[2, 3:] = A[3:, 2] = 1
    out = gin_layer(np.ones((6, 1)), A, np.eye(1), np.eye(1), 0.0)
    assert np.allclose(out[:, 0], [2, 2, 4, 2, 2, 2])


def test_a_layer_agrees_with_a_loop_over_the_nodes():
    rng = np.random.default_rng(3)
    X, A, W1, W2 = (
        rng.normal(size=(7, 3)),
        some_graph(7, 4),
        rng.normal(size=(3, 5)),
        rng.normal(size=(5, 2)),
    )
    got = gin_layer(X, A, W1, W2, -0.3)
    assert got.shape == (7, 2)
    for i in range(7):
        bag = 0.7 * X[i] + X[A[i] > 0].sum(axis=0)
        inside = [max(0, bag @ W1[:, h]) for h in range(5)]
        assert np.allclose(got[i], inside @ W2)
