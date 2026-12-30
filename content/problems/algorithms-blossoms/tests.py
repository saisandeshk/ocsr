import random
import time
from functools import cache

from _load import load_solution

mod = load_solution(__file__)
odd_parts = mod.odd_parts
largest_matching, bottleneck = mod.largest_matching, mod.bottleneck


def graph(n, edges):
    near = [[] for _ in range(n)]
    for v, w in edges:
        near[v].append(w)
        near[w].append(v)
    return near


def random_graph(n, m, rng):
    pairs = [(v, w) for w in range(n) for v in range(w)]
    return graph(n, rng.sample(pairs, min(m, len(pairs))))


def odd_ones(near, out):
    """The number of odd parts, counted with a table of who reaches whom."""
    label = {v: v for v in range(len(near)) if v not in out}
    for _ in label:
        for v in label:
            label[v] = min([label[v], *(label[w] for w in near[v] if w in label)])
    names = list(label.values())
    return sum(names.count(name) % 2 for name in set(names))


def pairs_in(near, partner):
    """Checks that it is a matching. returns: the number of pairs"""
    assert len(partner) == len(near)
    for v, w in enumerate(partner):
        assert w is None or (w in near[v] and partner[w] == v)
    return sum(w is not None for w in partner) // 2


def by_trying(near, rng):
    """A largest matching from all possibilities, for few vertices."""

    @cache
    def best(free):
        if not free:
            return ()
        v = min(free)
        found = [best(free - {v})]
        for w in near[v]:
            if w in free:
                found.append(((v, w), *best(free - {v, w})))
        rng.shuffle(found)
        return max(found, key=len)

    partner = [None] * len(near)
    for v, w in best(frozenset(range(len(near)))):
        partner[v], partner[w] = w, v
    return partner


def test_parts_of_odd_size_are_counted():
    near = graph(9, [(0, 1), (1, 2), (3, 4), (5, 6), (6, 7), (7, 5), (7, 8)])
    assert odd_parts(near, set()) == 1
    assert odd_parts(near, {1}) == 2
    assert odd_parts(near, {7}) == 2
    assert odd_parts(near, {1, 7, 3}) == 4
    assert odd_parts(near, set(range(9))) == 0
    assert odd_parts([[], []], set()) == 2 and odd_parts([], set()) == 0


def test_a_circle_of_odd_length_leaves_one_alone():
    for n in (3, 5, 7):
        near = graph(n, [(v, (v + 1) % n) for v in range(n)])
        partner = largest_matching(near)
        assert pairs_in(near, partner) == n // 2 and partner.count(None) == 1
        assert odd_ones(near, bottleneck(near, partner)) == 1 + len(
            bottleneck(near, partner)
        )


def test_the_way_leads_around_the_circle():
    edges = [(1, 2), (3, 4), (0, 1), (2, 3), (2, 4), (3, 5)]
    for _ in range(2):
        assert pairs_in(graph(6, edges), largest_matching(graph(6, edges))) == 3
        edges = [(5 - v, 5 - w) for v, w in edges]


def test_circles_inside_of_circles():
    inner = [(2, 3), (3, 4), (4, 5), (5, 6), (6, 2)]
    outer = [
        (0, 1),
        (1, 2),
        (4, 7),
        (7, 8),
        (8, 9),
        (9, 2),
        (8, 10),
        (10, 11),
        (11, 12),
    ]
    rng = random.Random(0)
    for _ in range(40):
        name = rng.sample(range(13), 13)
        edges = [(name[v], name[w]) for v, w in inner + outer]
        near = graph(13, rng.sample(edges, len(edges)))
        assert pairs_in(near, largest_matching(near)) == 6


def test_a_circle_that_grows_keeps_its_ways():
    rng = random.Random(4)
    for near in (
        [[6, 3], [5, 7, 2], [1, 7], [5, 0], [5], [4, 3, 1], [0, 7], [6, 2, 1]],
        [[7, 3, 2, 5], [8, 5], [7, 0, 9], [9, 0, 5], [9, 8], [1, 8, 9, 0, 3], [9]]
        + [[0, 2], [5, 4, 1], [2, 5, 3, 6, 4]],
    ):
        right = pairs_in(near, by_trying(near, rng))
        assert pairs_in(near, largest_matching(near)) == right == len(near) // 2


def test_small_graphs_agree_with_trying_everything():
    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(0, 10)
        near = random_graph(n, rng.randint(0, 2 * n), rng)
        kept = [list(row) for row in near]
        partner = largest_matching(near)
        assert pairs_in(near, partner) == pairs_in(near, by_trying(near, rng))
        assert near == kept


def test_a_center_with_three_triangles():
    edges = [(0, 1), (0, 4), (0, 7)]
    for a in (1, 4, 7):
        edges += [(a, a + 1), (a + 1, a + 2), (a + 2, a)]
    near = graph(10, edges)
    partner = largest_matching(near)
    assert pairs_in(near, partner) == 4
    assert bottleneck(near, partner) == {0}


def test_the_bottleneck_proves_any_largest_matching():
    rng = random.Random(2)
    for _ in range(300):
        n = rng.randint(0, 10)
        near = random_graph(n, rng.randint(0, 2 * n), rng)
        partner = by_trying(near, rng)
        kept = list(partner)
        out = bottleneck(near, partner)
        assert partner == kept
        assert odd_ones(near, out) - len(out) == partner.count(None)


def test_three_hundred_vertices_with_a_proof():
    rng = random.Random(3)
    start = time.thread_time()
    for m in (250, 400, 700):
        near = random_graph(300, m, rng)
        partner = largest_matching(near)
        out = bottleneck(near, partner)
        pairs_in(near, partner)
        assert odd_parts(near, out) - len(out) == partner.count(None)
    assert time.thread_time() - start < 10
