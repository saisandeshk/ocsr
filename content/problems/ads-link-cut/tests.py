import random
import time
from math import inf

import pytest

from _load import load_solution

mod = load_solution(__file__)
Node, splay, path, link, cut = mod.Node, mod.splay, mod.path, mod.link, mod.cut
cheapest = mod.cheapest


def names(top):
    """The names from left to right, read without changing the tree."""
    found, work = [], [(top, False, False)]
    while work:
        x, turned, done = work.pop()
        if x is None:
            continue
        if done:
            found.append(x.name)
            continue
        turned ^= x.flipped
        first, last = (x.right, x.left) if turned else (x.left, x.right)
        work += [(last, turned, False), (x, turned, True), (first, turned, False)]
    return found


def height(top):
    deepest, work = 0, [(top, 1)]
    while work:
        x, depth = work.pop()
        if x:
            deepest = max(deepest, depth)
            work += [(x.left, depth + 1), (x.right, depth + 1)]
    return deepest


def line_tree(weights, rng):
    """A binary tree of any shape for a line, and its nodes in order."""
    nodes = [Node(w, i) for i, w in enumerate(weights)]

    def build(low, high):
        if low == high:
            return None
        middle = rng.randrange(low, high)
        x = nodes[middle]
        x.left, x.right = build(low, middle), build(middle + 1, high)
        x.heaviest = max(nodes[low:high], key=lambda y: y.weight)
        for child in (x.left, x.right):
            if child:
                child.parent = x
        return x

    return build(0, len(nodes)), nodes


def way_by_search(neighbors, a, b):
    """The way from a to b in a forest, by trying all directions."""
    work = [(a, [a])]
    while work:
        x, way = work.pop()
        if x == b:
            return way
        work += [(y, [*way, y]) for y in neighbors[x] if y not in way]
    return None


def test_splay_brings_a_node_to_the_top_and_keeps_the_order():
    rng = random.Random(0)
    for n in (1, 2, 3, 4, 9, 40):
        weights = rng.sample(range(1000), n)
        for i in range(n):
            top, nodes = line_tree(weights, rng)
            outside = Node(5, "outside")
            top.parent = outside
            assert splay(nodes[i]) is None
            assert nodes[i].parent is outside, "the way to the line above is lost"
            assert outside.left is None and outside.right is None
            assert names(nodes[i]) == list(range(n))
            assert nodes[i].heaviest.weight == max(weights)


def test_splay_respects_the_sides_that_are_still_to_be_swapped():
    rng = random.Random(1)
    for i in range(12):
        top, nodes = line_tree(rng.sample(range(100), 12), rng)
        for x in nodes:
            x.flipped = rng.random() < 0.4
        before = names(top)
        splay(nodes[i])
        assert nodes[i].parent is None and names(nodes[i]) == before


def test_splay_makes_a_deep_tree_half_as_deep():
    nodes = [Node(i, i) for i in range(1000)]
    for low, high in zip(nodes, nodes[1:]):
        high.left, low.parent = low, high
    splay(nodes[0])
    assert height(nodes[0]) <= 502
    assert names(nodes[0]) == list(range(1000))


def test_the_way_through_a_small_network():
    a, b, c, d, e = nodes = [Node(w, n) for w, n in zip((3, 9, 1, 4, 7), "abcde")]
    link(a, b)
    link(c, b)
    link(c, d)
    assert names(path(a, d)) == ["a", "b", "c", "d"]
    assert names(path(d, a)) == ["d", "c", "b", "a"]
    assert path(d, a).heaviest is b and path(d, c).heaviest is d
    assert names(path(b, b)) == ["b"] and path(b, b).heaviest is b
    assert path(e, a) is None and path(a, e) is None
    cut(b, c)
    assert path(a, d) is None and names(path(b, a)) == ["b", "a"]
    link(e, a)
    link(e, d)
    assert names(path(c, b)) == ["c", "d", "e", "a", "b"]
    assert path(c, a).heaviest is e
    assert [x.name for x in nodes] == list("abcde")


@pytest.mark.parametrize("seed", range(4))
def test_thousands_of_changes_agree_with_a_search(seed):
    rng = random.Random(seed)
    n = (5, 12, 25, 40)[seed]
    nodes = [Node(w, i) for i, w in enumerate(rng.sample(range(1000), n))]
    neighbors = {i: set() for i in range(n)}
    for _ in range(600):
        a, b = rng.randrange(n), rng.randrange(n)
        way = way_by_search(neighbors, a, b)
        top = path(nodes[a], nodes[b])
        if way is None:
            assert top is None
            if rng.random() < 0.8:
                link(nodes[a], nodes[b])
                neighbors[a].add(b)
                neighbors[b].add(a)
            continue
        assert names(top) == way
        assert top.heaviest.weight == max(nodes[i].weight for i in way)
        if len(way) > 1 and rng.random() < 0.4:
            i = rng.randrange(len(way) - 1)
            a, b = way[i : i + 2] if rng.random() < 0.5 else way[i : i + 2][::-1]
            cut(nodes[a], nodes[b])
            neighbors[a].remove(b)
            neighbors[b].remove(a)


def test_a_line_of_ten_thousand_nodes_answers_quickly():
    rng = random.Random(3)
    nodes = [Node(i * 7919 % 10_007, i) for i in range(10_000)]
    begin = time.thread_time()
    for x, y in zip(nodes, nodes[1:]):
        link(x, y)
    for _ in range(300):
        i = rng.randrange(9000)
        j = rng.randrange(i + 1, 10_000)
        path(nodes[i], nodes[j])
        cut(nodes[i], nodes[i + 1])
        link(nodes[i + 1], nodes[i])
    assert time.thread_time() - begin < 3
    top = path(nodes[10], nodes[9000])
    assert top.heaviest.weight == max(i * 7919 % 10_007 for i in range(10, 9001))


def kruskal(n, offers):
    group, total = list(range(n)), 0
    for a, b, price in sorted(offers, key=lambda offer: offer[2]):
        old, new = group[a], group[b]
        if old != new:
            group = [new if g == old else g for g in group]
            total += price
    return total


def test_the_cheapest_network_after_every_offer():
    offers = [(0, 1, 4), (1, 2, 6), (2, 0, 5), (0, 2, 9), (3, 1, 8), (0, 3, 1)]
    before = list(offers)
    assert cheapest(4, offers) == [4, 10, 9, 9, 17, 10]
    assert offers == before
    assert cheapest(1, []) == [] and cheapest(3, iter([(2, 0, 7)])) == [7]
    assert cheapest(2, [(0, 1, 5), (1, 0, 5), (0, 1, 2), (0, 1, 3)]) == [5, 5, 2, 2]


@pytest.mark.parametrize("n, m", [(6, 40), (15, 120), (60, 150)])
def test_random_offers_agree_with_a_fresh_start_each_time(n, m):
    rng = random.Random(n)
    offers = [(*rng.sample(range(n), 2), rng.randrange(1, 30)) for _ in range(m)]
    totals = cheapest(n, offers)
    assert totals == [kruskal(n, offers[: k + 1]) for k in range(m)]
