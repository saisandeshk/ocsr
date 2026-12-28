import numpy as np

from _load import load_solution

mod = load_solution(__file__)
random_walks, cooccurrence = mod.random_walks, mod.cooccurrence


def star(N):
    A = np.zeros((N, N))
    A[0, 1:] = A[1:, 0] = 1
    return A


def test_every_node_starts_the_same_number_of_walks():
    walks = random_walks(star(4), 3, 5, np.random.default_rng(0))
    assert walks.shape == (12, 5) and walks.dtype.kind == "i"
    assert np.array_equal(walks[:, 0], [0, 1, 2, 3] * 3)


def test_each_step_goes_along_an_edge():
    A = mod.karate_club()
    walks = random_walks(A, 4, 25, np.random.default_rng(1))
    assert np.all(A[walks[:, :-1], walks[:, 1:]] == 1)
    assert len({tuple(w) for w in walks}) == len(walks)


def test_all_neighbors_are_equally_likely():
    walks = random_walks(star(5), 2000, 2, np.random.default_rng(2))
    from_center = walks[walks[:, 0] == 0, 1]
    assert np.allclose(
        np.bincount(from_center, minlength=5) / 2000,
        [0, 0.25, 0.25, 0.25, 0.25],
        atol=0.04,
    )


def test_a_long_walk_visits_nodes_by_their_degree():
    A = np.array([[0, 1, 1, 1], [1, 0, 1, 0], [1, 1, 0, 0], [1, 0, 0, 0]], dtype=float)
    walks = random_walks(A, 5, 1000, np.random.default_rng(3))
    assert np.allclose(
        np.bincount(walks.ravel()) / walks.size, A.sum(axis=1) / A.sum(), atol=0.02
    )


def test_pairs_within_the_window_by_hand():
    C = cooccurrence(np.array([[0, 1, 2, 1]]), 1, 4)
    assert np.array_equal(C, [[0, 1, 0, 0], [1, 0, 2, 0], [0, 2, 0, 0], [0, 0, 0, 0]])
    C = cooccurrence(np.array([[0, 1, 2, 1]]), 2, 4)
    assert np.array_equal(C, [[0, 1, 1, 0], [1, 2, 2, 0], [1, 2, 0, 0], [0, 0, 0, 0]])


def test_the_table_agrees_with_counting_every_pair():
    walks, slow = (
        np.random.default_rng(4).integers(0, 6, size=(7, 12)),
        np.zeros((6, 6)),
    )
    for walk in walks:
        for s in range(12):
            for t in range(12):
                slow[walk[s], walk[t]] += 0 < abs(s - t) <= 4
    assert np.array_equal(cooccurrence(walks, 4, 6), slow)


def test_members_with_the_same_friends_get_the_same_direction():
    A = mod.karate_club()
    walks = random_walks(A, 20, 40, np.random.default_rng(5))
    E = mod.embed(cooccurrence(walks, 2, 34), 8)
    assert np.min(E[[15, 18, 20, 22]] @ E[14]) > 0.9 and E[16] @ E[14] < 0.5
