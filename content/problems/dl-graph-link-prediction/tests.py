import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
hide_edges, adamic_adar, check = mod.hide_edges, mod.adamic_adar, mod.check


def some_graph(N, seed):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < 0.3, 1).astype(float)
    return A + A.T


def test_the_hidden_edges_are_gone_in_both_directions():
    A, before = some_graph(10, 0), some_graph(10, 0)
    rest, hidden = hide_edges(A, 5, np.random.default_rng(1))
    assert (
        hidden.shape == (5, 2)
        and len({tuple(p) for p in hidden}) == 5
        and np.all(hidden[:, 0] < hidden[:, 1])
    )
    assert np.array_equal(rest, rest.T) and rest.sum() == A.sum() - 10
    assert np.all(A[hidden[:, 0], hidden[:, 1]] == 1) and np.all(
        rest[hidden[:, 0], hidden[:, 1]] == 0
    )
    assert np.array_equal(A, before)


def test_every_edge_can_be_hidden():
    A, rng, seen = (
        np.ones((4, 4)) - np.eye(4),
        np.random.default_rng(2),
        np.zeros((4, 4)),
    )
    for _ in range(3000):
        _, hidden = hide_edges(A, 2, rng)
        seen[hidden[:, 0], hidden[:, 1]] += 1
    assert np.allclose(seen[np.triu_indices(4, 1)] / 3000, 2 / 6, atol=0.04)


def test_common_friends_by_hand():
    # 0 and 1 share 2, who has three neighbors, and 3, who has two.
    A = np.zeros((5, 5))
    for i, j in [(0, 2), (1, 2), (0, 3), (1, 3), (2, 4)]:
        A[i, j] = A[j, i] = 1
    s = adamic_adar(A)
    assert np.isclose(s[0, 1], 1 / math.log(3) + 1 / math.log(2)) and np.isclose(
        s[1, 0], s[0, 1]
    )
    assert (
        np.isclose(s[0, 4], 1 / math.log(3))
        and s[0, 2] == 0
        and np.all(np.diag(s) == 0)
    )


def test_the_scores_agree_with_sets_of_neighbors():
    A = some_graph(12, 3)
    A[5] = A[:, 5] = 0
    A[5, 6] = A[6, 5] = 1
    near = [set(np.flatnonzero(row)) for row in A]
    want = [
        [
            sum(1 / math.log(len(near[w])) for w in near[u] & near[v]) if u != v else 0
            for v in range(12)
        ]
        for u in range(12)
    ]
    got = adamic_adar(A)
    assert np.all(np.isfinite(got)) and np.allclose(got, want)


def test_edges_that_are_not_hidden_are_left_out_of_the_check():
    A = np.zeros((4, 4))
    for i, j in [(0, 1), (1, 2), (2, 3)]:
        A[i, j] = A[j, i] = 1
    # Without an edge: (0, 2), (0, 3), (1, 3).
    # The known edges (1, 2) and (2, 3) have the best scores.
    scores = np.zeros((4, 4))
    for i, j, s in [(0, 1, 5), (1, 2, 9), (2, 3, 9), (0, 2, 1), (0, 3, 7), (1, 3, 5)]:
        scores[i, j] = scores[j, i] = s
    assert np.isclose(check(scores, A, np.array([[0, 1]])), (1 + 0 + 0.5) / 3)


def test_scores_that_know_nothing_give_one_half():
    A = some_graph(15, 4)
    _, hidden = hide_edges(A, 6, np.random.default_rng(5))
    assert check(np.zeros((15, 15)), A, hidden) == 0.5 and check(A, A, hidden) == 1


def test_a_leak_makes_a_method_look_better_than_it_is():
    A, honest, leaky = mod.karate_club(), [], []
    for seed in range(20):
        rest, hidden = hide_edges(A, 8, np.random.default_rng(seed + 500))
        honest.append(check(mod.low_rank(rest, 6), A, hidden))
        leaky.append(check(mod.low_rank(A, 6), A, hidden))
    assert 0.6 < np.mean(honest) < 0.85 and np.mean(leaky) > 0.95
