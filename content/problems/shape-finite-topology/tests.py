import random
import time
from itertools import combinations, product

from _load import load_solution

mod = load_solution(__file__)
is_topology, is_continuous, pieces = mod.is_topology, mod.is_continuous, mod.pieces


def nearest(n, arrows):
    """The closest neighborhood of each point: everything that arrows lead to."""
    near = [{x} for x in range(n)]
    for _ in range(n):
        for x, y in arrows:
            near[x] |= near[y]
    return near


def space(n, near):
    """All sets that contain the neighborhood of each of their points."""
    return [
        frozenset(s)
        for k in range(n + 1)
        for s in combinations(range(n), k)
        if all(near[x] <= set(s) for x in s)
    ]


def some_space(n, rng, count):
    near = nearest(n, [(rng.randrange(n), rng.randrange(n)) for _ in range(count)])
    opens = space(n, near)
    rng.shuffle(opens)
    return near, opens


def same(parts, want):
    return sorted(map(sorted, parts)) == sorted(map(sorted, want))


def test_all_topologies_on_three_points():
    middle = [frozenset(s) for k in (1, 2) for s in combinations(range(3), k)]
    ends = [frozenset(), frozenset(range(3))]
    good = [
        ends + list(some)
        for k in range(7)
        for some in combinations(middle, k)
        if is_topology(3, ends + list(some))
    ]
    # The numbers are known: 29 topologies, and 19 of them in one piece.
    assert len(good) == 29 and sum(len(pieces(3, opens)) == 1 for opens in good) == 19


def test_missing_sets_are_noticed():
    rng = random.Random(0)
    assert is_topology(1, [frozenset(), frozenset([0])]) is True
    assert not is_topology(2, [frozenset(), frozenset([0])])
    assert not is_topology(2, [frozenset([0, 1]), frozenset([0])])
    for _ in range(30):
        n = rng.randint(2, 6)
        near, opens = some_space(n, rng, n)
        assert is_topology(n, opens)
        # Without one of the closest neighborhoods, an intersection is missing.
        needed = frozenset(near[rng.randrange(n)])
        others = [s for s in opens if s != needed]
        inner = [s for s in others if needed < s]
        meet = frozenset(range(n)).intersection(*inner) if inner else None
        if meet == needed or len(needed) == n:
            assert not is_topology(n, others)


def test_continuity_point_by_point():
    # The same in other words: what is close to x goes to what is close to f(x).
    rng = random.Random(1)
    seen = set()
    for _ in range(25):
        n, m = rng.randint(1, 4), rng.randint(1, 4)
        near, opens = some_space(n, rng, rng.randint(0, 5))
        near2, targets = some_space(m, rng, rng.randint(0, 5))
        for f in product(range(m), repeat=n):
            want = all(f[y] in near2[f[x]] for x in range(n) for y in near[x])
            assert is_continuous(list(f), opens, targets) == want
            seen.add(want)
    assert seen == {True, False}


def test_the_pieces_of_a_space():
    rng = random.Random(2)
    for _ in range(40):
        n = rng.randint(1, 8)
        near, opens = some_space(n, rng, rng.randint(0, n))
        parts = [{x} for x in range(n)]
        for x in range(n):
            touched = [p for p in parts if p & near[x]]
            parts = [p for p in parts if not p & near[x]] + [set().union(*touched)]
        assert same(pieces(n, opens), parts)


def test_the_two_extreme_spaces():
    every = space(5, [{x} for x in range(5)])
    assert len(every) == 32 and same(pieces(5, every), [[x] for x in range(5)])
    coarse = [frozenset(range(5)), frozenset()]
    assert same(pieces(5, coarse), [range(5)])
    # Each function is continuous from the fine space, and each one to the coarse.
    f = [3, 1, 4, 1, 0]
    assert is_continuous(f, every, coarse) and is_continuous(f, coarse, coarse)
    assert not is_continuous(f, coarse, every) and is_continuous([2] * 5, coarse, every)


def test_a_connected_space_stays_in_one_piece():
    near = nearest(4, [(1, 0), (1, 2), (3, 2), (3, 0)])
    ring = space(4, near)
    near2, two = nearest(4, [(0, 1), (2, 3)]), None
    two = space(4, near2)
    assert len(pieces(4, ring)) == 1 and same(pieces(4, two), [[0, 1], [2, 3]])
    found = [
        f for f in product(range(4), repeat=4) if is_continuous(list(f), ring, two)
    ]
    assert found and all(set(f) <= {0, 1} or set(f) <= {2, 3} for f in found)


def test_two_thousand_sets_in_time():
    n = 11
    every = space(n, [{x} for x in range(n)])
    assert len(every) == 2048
    start = time.thread_time()
    assert len(pieces(n, every)) == n and is_continuous(list(range(n)), every, every)
    assert time.thread_time() - start < 2
