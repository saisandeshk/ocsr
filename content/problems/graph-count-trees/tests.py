import random
import time
from fractions import Fraction
from itertools import combinations

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
trees, resistance = mod.trees, mod.resistance


def in_one_piece(n, edges):
    group = list(range(n))
    for a, b in edges:
        old, new = group[a], group[b]
        group = [new if g == old else g for g in group]
    return len(set(group)) == 1


def counted(n, edges):
    """Goes through all choices of n - 1 edges."""
    return sum(in_one_piece(n, some) for some in combinations(edges, n - 1))


def some_graph(rng, n, count):
    return [tuple(rng.sample(range(n), 2)) for _ in range(count)]


def test_small_graphs_by_going_through_all():
    rng = random.Random(0)
    for _ in range(80):
        n = rng.randint(2, 6)
        edges = some_graph(rng, n, rng.randint(0, 9))
        assert trees(n, edges) == counted(n, edges), (n, edges)


def test_the_smallest_cases_of_all():
    assert trees(1, []) == 1 and trees(2, []) == 0
    assert trees(2, [(0, 1)] * 3) == 3 and trees(4, [(0, 1), (2, 3)]) == 0


def test_all_nodes_connected_with_all():
    for n in range(2, 13):
        assert trees(n, list(combinations(range(n), 2))) == n ** (n - 2)
    found = trees(40, list(combinations(range(40), 2)))
    assert found == 40**38 and type(found) is int


def test_two_camps_and_a_ring():
    # Each of a nodes with each of b others: a ** (b - 1) * b ** (a - 1) trees.
    for a, b in ((2, 3), (4, 5), (7, 3)):
        assert trees(a + b, [(i, a + j) for i in range(a) for j in range(b)]) == (
            a ** (b - 1) * b ** (a - 1))
    # From a ring one takes out any single edge.
    assert trees(30, [(i, (i + 1) % 30) for i in range(30)]) == 30


def test_wires_in_a_row_and_side_by_side():
    assert resistance(5, [(0, 1), (1, 2), (2, 3), (3, 4)], 0, 3) == 3
    assert resistance(2, [(0, 1)] * 4, 1, 0) == Fraction(1, 4)
    # A wire of 1 and a way of 2 side by side.
    assert resistance(3, [(0, 1), (1, 2), (2, 0)], 0, 1) == Fraction(2, 3)
    assert isinstance(resistance(2, [(0, 1)], 0, 1), Fraction)


def test_the_resistance_from_the_voltages():
    rng = random.Random(1)
    for _ in range(40):
        n = rng.randint(2, 9)
        edges = [(i, rng.randrange(i)) for i in range(1, n)] + some_graph(rng, n, 6)
        a, b = rng.sample(range(n), 2)
        # Each wire: the current is the difference of the voltages.
        wires = np.zeros((len(edges), n))
        for row, (i, j) in zip(wires, edges):
            row[i], row[j] = 1, -1
        current = np.zeros(n)
        current[b], current[a] = 1, -1
        u = np.linalg.lstsq(wires.T @ wires, current, rcond=None)[0]
        assert abs(float(resistance(n, edges, a, b)) - (u[b] - u[a])) < 1e-9


def test_the_share_of_trees_with_a_wire():
    rng = random.Random(2)
    for _ in range(20):
        n = rng.randint(3, 6)
        edges = [(i, rng.randrange(i)) for i in range(1, n)] + some_graph(rng, n, 4)
        a, b = edges[-1]
        without = counted(n, edges[:-1])
        assert resistance(n, edges, a, b) == 1 - Fraction(without, counted(n, edges))


def test_forty_nodes_in_time():
    rng = random.Random(3)
    edges = [(i, rng.randrange(i)) for i in range(1, 40)] + some_graph(rng, 40, 250)
    start = time.thread_time()
    assert trees(40, edges) > 10**30
    assert time.thread_time() - start < 1
