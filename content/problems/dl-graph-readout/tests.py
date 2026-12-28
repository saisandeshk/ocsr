import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
collate, readout = mod.collate, mod.readout


def no_edges():
    return np.zeros((0, 2), dtype=int)


def some_graphs(sizes, seed):
    rng = np.random.default_rng(seed)
    return [
        (
            rng.normal(size=(n, 3)),
            rng.integers(0, n, size=(2 * n, 2)) if n else no_edges(),
        )
        for n in sizes
    ]


def test_the_nodes_get_new_numbers():
    a = np.array([[1.0], [2.0]]), np.array([[0, 1]])
    b = np.array([[3.0], [4.0], [5.0]]), np.array([[2, 0], [0, 1]])
    c = np.array([[6.0], [7.0]]), np.array([[1, 0]])
    x, edges, owner = collate([a, b, c])
    assert np.array_equal(x[:, 0], [1, 2, 3, 4, 5, 6, 7])
    assert np.array_equal(edges, [[0, 1], [4, 2], [2, 3], [6, 5]])
    assert np.array_equal(owner, [0, 0, 1, 1, 1, 2, 2])
    assert edges.dtype.kind == "i" and owner.dtype.kind == "i"


def test_every_edge_still_joins_the_same_two_nodes():
    graphs = some_graphs([4, 1, 7, 3], 0)
    x, edges, owner = collate(graphs)
    ends = np.concatenate(
        [np.stack([x[e[:, 0]], x[e[:, 1]]]) for x, e in graphs], axis=1
    )
    assert np.array_equal(np.stack([x[edges[:, 0]], x[edges[:, 1]]]), ends)
    assert np.array_equal(owner[edges[:, 0]], owner[edges[:, 1]])


def test_graphs_without_edges_or_nodes_are_allowed():
    lonely, empty = (np.ones((2, 3)), no_edges()), (np.zeros((0, 3)), no_edges())
    x, edges, owner = collate([empty, lonely, empty, *some_graphs([2], 1), empty])
    assert (
        x.shape == (4, 3) and np.array_equal(owner, [1, 1, 3, 3]) and np.all(edges >= 2)
    )


def test_three_ways_to_pool():
    h, owner = np.array([[1.0, -1.0], [3.0, -5.0], [10.0, -2.0]]), np.array([0, 0, 1])
    assert np.allclose(readout(h, owner, 2, "sum"), [[4, -6], [10, -2]])
    assert np.allclose(readout(h, owner, 2, "mean"), [[2, -3], [10, -2]])
    assert np.allclose(readout(h, owner, 2, "max"), [[3, -1], [10, -2]])


def test_a_graph_without_nodes_gets_zeros():
    h, owner = np.full((3, 2), -4.0), np.array([1, 1, 2])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for how, two in (("sum", -8), ("mean", -4), ("max", -4)):
            assert np.array_equal(readout(h, owner, 4, how)[:, 0], [0, two, -4, 0])


def test_it_is_the_same_as_one_graph_after_the_other():
    graphs = some_graphs([5, 2, 9, 1], 2)
    x, _, owner = collate(graphs)
    for how, f in (("sum", np.sum), ("mean", np.mean), ("max", np.max)):
        assert np.allclose(readout(x, owner, 4, how), [f(g, axis=0) for g, _ in graphs])


def test_the_order_of_the_nodes_does_not_matter():
    rng = np.random.default_rng(3)
    h, owner, p = (
        rng.normal(size=(12, 2)),
        rng.integers(0, 3, size=12),
        rng.permutation(12),
    )
    for how in ("sum", "mean", "max"):
        assert np.allclose(readout(h, owner, 3, how), readout(h[p], owner[p], 3, how))


def test_the_graphs_stay_as_they_were():
    graphs = some_graphs([3, 4], 4)
    before = [(x.copy(), e.copy()) for x, e in graphs]
    x, edges, owner = collate(graphs)
    readout(x, owner, 2, "max")
    assert all(
        np.array_equal(a, b) for g, old in zip(graphs, before) for a, b in zip(g, old)
    )
