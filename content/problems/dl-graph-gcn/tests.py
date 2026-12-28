import numpy as np

from _load import load_solution

mod = load_solution(__file__)
normalize, gcn_layer, gcn_layer_back = mod.normalize, mod.gcn_layer, mod.gcn_layer_back


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.3, 1).astype(float)
    return A + A.T


def test_a_chain_of_three_by_hand():
    A = np.array([[0.0, 1, 0], [1, 0, 1], [0, 1, 0]])
    a, b = 1 / 2, 1 / np.sqrt(6)
    assert np.allclose(normalize(A), [[a, b, 0], [b, 1 / 3, b], [0, b, a]])


def test_a_node_without_neighbors_keeps_its_features():
    A = np.zeros((3, 3))
    A[0, 1] = A[1, 0] = 1
    H = np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]])
    out = gcn_layer(H, normalize(A), np.eye(2))
    assert np.allclose(out, [[2, 3], [2, 3], [5, 6]])


def test_the_weights_of_edges_are_used():
    A = np.array([[0.0, 3.0], [3.0, 0.0]])
    assert np.allclose(normalize(A), [[0.25, 0.75], [0.75, 0.25]])


def test_no_direction_is_ever_stretched():
    for seed in range(5):
        A_hat = normalize(some_graph(12, seed))
        values = np.linalg.eigvalsh(A_hat)
        assert (
            np.allclose(A_hat, A_hat.T) and np.isclose(values[-1], 1) and values[0] > -1
        )


def test_a_layer_is_a_sum_over_neighbors():
    rng = np.random.default_rng(0)
    A, H, W = some_graph(8, 7), rng.normal(size=(8, 3)), rng.normal(size=(3, 5))
    out = gcn_layer(H, normalize(A), W)
    assert out.shape == (8, 5)
    d = A.sum(axis=1) + 1
    for i in range(8):
        near = [i, *np.flatnonzero(A[i])]
        assert np.allclose(out[i], sum(H[j] @ W / np.sqrt(d[i] * d[j]) for j in near))


def test_the_way_back_agrees_with_small_steps():
    rng = np.random.default_rng(1)
    A_hat, H, W = (
        normalize(some_graph(6, 2)),
        rng.normal(size=(6, 3)),
        rng.normal(size=(3, 2)),
    )
    grad = rng.normal(size=(6, 2))
    loss = lambda H, W: (gcn_layer(H, A_hat, W) * grad).sum()
    grad_H, grad_W = gcn_layer_back(grad, H, A_hat, W)
    assert grad_H.shape == H.shape and grad_W.shape == W.shape
    for i, j in np.ndindex(H.shape):
        step = np.zeros_like(H)
        step[i, j] = 1e-4
        assert np.isclose(grad_H[i, j], (loss(H + step, W) - loss(H - step, W)) / 2e-4)
    for i, j in np.ndindex(W.shape):
        step = np.zeros_like(W)
        step[i, j] = 1e-4
        assert np.isclose(grad_W[i, j], (loss(H, W + step) - loss(H, W - step)) / 2e-4)


def test_two_labels_are_enough_for_the_karate_club():
    A, club = mod.karate_club()
    for known in ({0: 0, 33: 1}, {1: 0, 32: 1}):
        assert (mod.train(A, known).argmax(axis=1) == club).sum() >= 31


def test_the_graph_stays_as_it_was():
    A = some_graph(5, 3)
    before = A.copy()
    gcn_layer(np.eye(5), normalize(A), np.eye(5))
    assert np.array_equal(A, before)
