import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gat_scores, gatv2_scores, attend = mod.gat_scores, mod.gatv2_scores, mod.attend

leaky = lambda x: np.where(x > 0, x, 0.2 * x)


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.4, 1).astype(float)
    return A + A.T


def test_the_scores_of_two_nodes_by_hand():
    H = np.array([[1.0], [-2.0]])
    # The first half of a belongs to the node that asks: 1 * h_i + 3 * h_j.
    assert np.allclose(
        gat_scores(H, np.array([[1.0]]), np.array([1.0, 3.0])), [[4, -1], [1, -1.6]]
    )


def test_both_scores_agree_with_a_loop_over_the_pairs():
    rng = np.random.default_rng(0)
    H, W, a = rng.normal(size=(6, 3)), rng.normal(size=(3, 4)), rng.normal(size=8)
    W2, a2 = rng.normal(size=(6, 5)), rng.normal(size=5)
    one, two = gat_scores(H, W, a), gatv2_scores(H, W2, a2)
    assert one.shape == two.shape == (6, 6)
    for i in range(6):
        for j in range(6):
            assert np.isclose(
                one[i, j], leaky(np.concatenate([H[i] @ W, H[j] @ W]) @ a)
            )
            assert np.isclose(two[i, j], leaky(np.concatenate([H[i], H[j]]) @ W2) @ a2)


def test_all_nodes_rank_their_neighbors_alike_in_the_first_form():
    rng = np.random.default_rng(1)
    for _ in range(20):
        order = np.argsort(
            gat_scores(
                rng.normal(size=(7, 3)), rng.normal(size=(3, 4)), rng.normal(size=8)
            ),
            axis=1,
        )
        assert np.all(order == order[0])


def test_the_second_form_can_rank_differently():
    H = np.array([[3.0, 1], [5, 2], [1, 3], [2, 4], [4, 5]])
    W = np.array([[1.0, -1], [0, 0], [0, 0], [-1, 1]])
    scores = gatv2_scores(H, W, np.array([-1.0, -1.0]))
    assert np.allclose(scores, -0.8 * np.abs(H[:, :1] - H[:, 1]))


def test_the_weights_are_shared_among_the_neighbors():
    rng = np.random.default_rng(2)
    A, scores, values = (
        some_graph(8, 3),
        rng.normal(size=(8, 8)),
        rng.normal(size=(8, 2)),
    )
    alpha, out = attend(values, scores, A)
    assert np.allclose(alpha.sum(axis=1), 1)
    for i in range(8):
        near = sorted([i, *np.flatnonzero(A[i])])
        share = np.exp(scores[i, near]) / np.exp(scores[i, near]).sum()
        assert np.allclose(alpha[i, near], share) and np.isclose(
            alpha[i, near].sum(), 1
        )
        assert np.allclose(out[i], share @ values[near])


def test_a_node_without_neighbors_looks_at_itself():
    A = np.zeros((3, 3))
    A[0, 1] = A[1, 0] = 1
    alpha, out = attend(np.array([[1.0], [2.0], [5.0]]), np.zeros((3, 3)), A)
    assert np.allclose(
        alpha, [[0.5, 0.5, 0], [0.5, 0.5, 0], [0, 0, 1]]
    ) and np.allclose(out[:, 0], [1.5, 1.5, 5])


def test_large_scores_do_no_harm():
    A = np.ones((3, 3)) - np.eye(3)
    scores = np.array([[1000.0, 999, 0], [-1000, -1000, -1000], [0, 5000, -5000]])
    alpha, _ = attend(np.eye(3), scores, A)
    e = np.exp(1)
    assert np.allclose(alpha, [[e / (e + 1), 1 / (e + 1), 0], [1 / 3] * 3, [0, 1, 0]])


def test_scores_outside_the_graph_have_no_effect():
    A, rng = some_graph(6, 5), np.random.default_rng(6)
    scores, values = rng.normal(size=(6, 6)), rng.normal(size=(6, 2))
    wild = np.where(A + np.eye(6) > 0, scores, 1e6)
    assert np.allclose(attend(values, scores, A)[1], attend(values, wild, A)[1])
