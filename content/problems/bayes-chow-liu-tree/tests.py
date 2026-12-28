import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
chow_liu_tree, total_bits = mod.chow_liu_tree, mod.total_bits


import numpy as np
import pytest


def bits(a, b):
    n, total = len(a), 0.0
    for u, v in set(zip(a.tolist(), b.tolist())):
        p = np.mean((a == u) & (b == v))
        total += p * np.log2(p / (np.mean(a == u) * np.mean(b == v)))
    return total


def grown(seed, parents, N=1500, wrong=0.15, values=2):
    """Columns that copy their parent, with some mistakes."""
    rng = np.random.default_rng(seed)
    X = np.zeros((N, len(parents)), dtype=int)
    for i, parent in enumerate(parents):
        fresh = rng.integers(0, values, size=N)
        X[:, i] = (
            fresh
            if parent is None
            else np.where(rng.random(N) < wrong, fresh, X[:, parent])
        )
    return X


def connected(edges, D):
    seen = {0}
    for _ in range(D):
        seen |= {b for a, b in edges if a in seen} | {a for a, b in edges if b in seen}
    return len(seen) == D


def test_two_columns_make_one_edge():
    X = np.array([[0, 1], [1, 0], [0, 1]])
    assert chow_liu_tree(X) == [(0, 1)] and chow_liu_tree(X[:, :1]) == []


def test_a_chain_is_found_and_not_its_shortcuts():
    # 0 -> 1 -> 2 -> 3, so 0 and 3 agree a lot without speaking to each other.
    X = grown(0, [None, 0, 1, 2])
    assert bits(X[:, 0], X[:, 3]) > 0.1 and chow_liu_tree(X) == [(0, 1), (1, 2), (2, 3)]


def test_a_star_and_mixed_columns():
    X = grown(1, [None, 0, 0, 0, 2], values=4)
    names = np.array(
        [3, 0, 4, 1, 2]
    )  # column i of the old table is column names[i] of the new one
    Y = np.zeros_like(X)
    Y[:, names] = X
    want = sorted(
        tuple(sorted((int(names[a]), int(names[b]))))
        for a, b in ((0, 1), (0, 2), (0, 3), (2, 4))
    )
    assert chow_liu_tree(Y) == want


def test_it_is_a_tree_even_without_any_dependence():
    X = np.random.default_rng(2).integers(0, 3, size=(200, 7))
    edges = chow_liu_tree(X)
    assert (
        len(edges) == 6
        and connected(edges, 7)
        and edges == sorted(edges)
        and all(a < b for a, b in edges)
    )


def test_no_other_tree_has_more_bits():
    X = grown(3, [None, 0, 0, 1, 1], N=60, wrong=0.6, values=3)
    table = {
        (i, j): bits(X[:, i], X[:, j]) for i, j in itertools.combinations(range(5), 2)
    }
    trees = [t for t in itertools.combinations(table, 4) if connected(t, 5)]
    assert len(trees) == 125
    got = chow_liu_tree(X)
    assert sum(table[e] for e in got) == pytest.approx(
        max(sum(table[e] for e in t) for t in trees)
    )


def test_the_bits_along_the_edges():
    X = np.array([[0, 0, 5], [0, 0, 6], [1, 1, 5], [1, 1, 6]])
    got = total_bits(X, [(0, 1), (1, 2)])
    assert got == pytest.approx(1.0) and type(got) is float and total_bits(X, []) == 0


def test_a_constant_column_is_connected_as_well():
    X = np.array([[0, 7, 0], [1, 7, 1], [0, 7, 0], [1, 7, 1]])
    edges = chow_liu_tree(X)
    assert (0, 2) in edges and len(edges) == 2 and connected(edges, 3)


def test_exactly_one_of_two_leaves_no_trace_in_pairs():
    a, b = np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1])
    X = np.column_stack([a, b, a ^ b])
    copy = X.copy()
    assert total_bits(X, chow_liu_tree(X)) == pytest.approx(
        0, abs=1e-12
    ) and np.array_equal(X, copy)
