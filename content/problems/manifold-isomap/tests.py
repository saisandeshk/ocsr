import itertools
import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
neighbor_graph, shortest_ways, isomap = (
    mod.neighbor_graph,
    mod.shortest_ways,
    mod.isomap,
)


import numpy as np
import pytest

inf = np.inf


def spiral(n):
    t = np.linspace(1.5 * np.pi, 5 * np.pi, n)
    X = np.column_stack([t * np.cos(t), t * np.sin(t)])
    return X, np.append(0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1)))


def test_an_edge_exists_if_one_of_the_two_wants_it():
    # 0 and 1 choose each other. 5 chooses 1, which does not choose it back.
    G = neighbor_graph(np.array([[0.0], [1.0], [5.0]]), 1)
    assert G.tolist() == [[0, 1, inf], [1, 0, 4], [inf, 4, 0]]


def test_the_edges_have_the_length_of_the_distance():
    X = np.random.default_rng(0).normal(size=(15, 3))
    G = neighbor_graph(X, 4)
    d = np.sqrt(((X[:, None] - X) ** 2).sum(axis=2))
    near = [set(sorted(range(15), key=lambda j: d[i, j])[1:5]) for i in range(15)]
    for i, j in itertools.product(range(15), repeat=2):
        want = 0 if i == j else d[i, j] if j in near[i] or i in near[j] else inf
        assert G[i, j] == pytest.approx(want)


def test_ways_by_hand():
    G = np.array(
        [[0, 4, 1, inf], [4, 0, 2, inf], [1, 2, 0, 7], [inf, inf, 7, 0]], dtype=float
    )
    assert shortest_ways(G).tolist() == [
        [0, 3, 1, 8],
        [3, 0, 2, 9],
        [1, 2, 0, 7],
        [8, 9, 7, 0],
    ]


def test_the_last_point_can_be_a_stop_on_the_way_too():
    G = np.array([[0, inf, 1], [inf, 0, 2], [1, 2, 0]])
    assert shortest_ways(G).tolist() == [[0, 3, 1], [3, 0, 2], [1, 2, 0]]


def test_where_there_is_no_way_stays_infinity():
    G = np.array([[0, 1, inf], [1, 0, inf], [inf, inf, 0]])
    assert shortest_ways(G).tolist() == G.tolist()


def test_ways_agree_with_trying_all():
    rng = np.random.default_rng(1)
    G = np.where(
        rng.random((6, 6)) < 0.5, rng.integers(1, 20, size=(6, 6)), inf
    ).astype(float)
    G = np.minimum(G, G.T)
    np.fill_diagonal(G, 0)
    got = shortest_ways(G)
    for a, b in itertools.combinations(range(6), 2):
        rest = [x for x in range(6) if x not in (a, b)]
        stops = [p for n in range(5) for p in itertools.permutations(rest, n)]
        assert got[a, b] == min(
            sum(G[u, v] for u, v in itertools.pairwise((a, *p, b))) for p in stops
        )


def test_a_spiral_is_unrolled():
    X, along = spiral(100)
    got = isomap(X, 2, 1)
    assert got.shape == (100, 1) and abs(np.corrcoef(got[:, 0], along)[0, 1]) > 0.9999
    assert np.ptp(got) == pytest.approx(along[-1], rel=0.01)


def test_with_all_as_neighbors_it_is_the_straight_map():
    X = np.random.default_rng(2).normal(size=(20, 2))
    got = isomap(X, 19, 2)
    d = lambda A: np.sqrt(((A[:, None] - A) ** 2).sum(axis=2))
    assert np.allclose(d(got), d(X))


def test_pieces_are_refused():
    X = np.array([[0.0], [1.0], [2.0], [100.0], [101.0], [102.0]])
    with pytest.raises(ValueError):
        isomap(X, 2, 1)
    assert np.ptp(isomap(X, 3, 1)) == pytest.approx(102)


def test_three_hundred_points_are_quick_and_stay_as_they_are():
    X = spiral(300)[0]
    copy, start = X.copy(), time.thread_time()
    G = neighbor_graph(X, 2)
    before = G.copy()
    shortest_ways(G)
    assert (
        time.thread_time() - start < 5
        and np.array_equal(X, copy)
        and np.array_equal(G, before)
    )
