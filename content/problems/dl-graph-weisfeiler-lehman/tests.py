import numpy as np

from _load import load_solution

mod = load_solution(__file__)
refine, stable_colors, told_apart, graph = (
    mod.refine,
    mod.stable_colors,
    mod.told_apart,
    mod.graph,
)


def some_graph(N, seed, share=0.3):
    A = np.triu(np.random.default_rng(seed).random((N, N)) < share, 1).astype(float)
    return A + A.T


def groups(colors):
    """Which nodes have the same color, whatever the numbers are."""
    return np.equal.outer(colors, colors)


def test_the_first_round_counts_neighbors():
    A = graph(5, [(0, 1), (0, 2), (0, 3)])
    # Signatures: (0, 000) for node 0, (0, 0) for 1 to 3, (0, nothing) for 4.
    # In order: nothing, 0, 000.
    assert refine(A, np.zeros(5, dtype=int)).tolist() == [2, 1, 1, 1, 0]


def test_the_own_color_is_part_of_the_signature():
    A = graph(4, [(0, 1), (2, 3)])
    # (0, 1), (1, 0), (1, 1), (1, 1) are the signatures.
    assert refine(A, np.array([0, 1, 1, 1])).tolist() == [0, 1, 2, 2]


def test_it_matters_how_often_a_color_appears():
    A = graph(7, [(0, 1), (0, 2), (0, 3), (4, 1), (4, 2), (4, 5)])
    # Node 0 has neighbors of the colors 1, 1, 2 and node 4 of the colors 1, 1, 3,
    # then of 1, 1, 2 and 1, 2, 2.
    new = refine(A, np.array([0, 1, 1, 2, 0, 2, 9]))
    assert new[0] == new[4]
    new = refine(A, np.array([0, 1, 2, 2, 0, 1, 9]))
    assert new[0] != new[4]


def test_a_chain_ends_with_the_distance_from_the_ends():
    chain = graph(7, [(i, i + 1) for i in range(6)])
    away = np.array([0, 1, 2, 3, 2, 1, 0])
    colors = stable_colors(chain)
    assert np.array_equal(groups(colors), groups(away)) and set(colors) == {0, 1, 2, 3}


def test_stable_means_that_another_round_changes_nothing():
    for seed in range(6):
        A = some_graph(12, seed, 0.15)
        colors = stable_colors(A)
        assert np.array_equal(groups(refine(A, colors)), groups(colors))
        again = np.zeros(12, dtype=int)
        for _ in range(12):
            again = refine(A, again)
        assert np.array_equal(groups(again), groups(colors))


def test_other_names_for_the_nodes_are_no_difference():
    for seed in range(6):
        A, p = some_graph(9, seed), np.random.default_rng(seed + 50).permutation(9)
        assert np.array_equal(stable_colors(A)[p], stable_colors(A[p][:, p]))
        assert told_apart(A, A[p][:, p]) is False


def test_graphs_that_the_colors_tell_apart():
    chain, star = graph(4, [(0, 1), (1, 2), (2, 3)]), graph(4, [(0, 1), (0, 2), (0, 3)])
    assert told_apart(chain, star) and told_apart(
        chain, graph(5, [(0, 1), (1, 2), (2, 3)])
    )
    # The same numbers of neighbors, 1, 1, 1, 2, 2, 3,
    # but in one tree the 2s are next to each other.
    one = graph(6, [(0, 1), (0, 2), (0, 3), (3, 4), (4, 5)])
    other = graph(6, [(0, 1), (0, 2), (0, 3), (2, 4), (3, 5)])
    assert told_apart(one, other)


def test_two_graphs_are_colored_together():
    # Each on its own, both are full of nodes with the color 0.
    ring, full = graph(4, [(0, 1), (1, 2), (2, 3), (3, 0)]), np.ones((4, 4)) - np.eye(4)
    assert set(stable_colors(ring)) == set(stable_colors(full)) == {0}
    assert told_apart(ring, full)


def test_graphs_that_the_colors_confuse():
    ring = lambda *nodes: list(zip(nodes, nodes[1:] + nodes[:1]))
    six, triangles = (
        graph(6, ring(0, 1, 2, 3, 4, 5)),
        graph(6, ring(0, 1, 2) + ring(3, 4, 5)),
    )
    assert told_apart(six, triangles) is False
