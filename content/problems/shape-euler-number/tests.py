import random
import time
from itertools import combinations

from _load import load_solution

mod = load_solution(__file__)
euler, is_closed, kind = mod.euler, mod.is_closed, mod.kind

BALL = list(combinations(range(4), 3))
PLANE = [
    (0, 1, 2),
    (0, 2, 3),
    (0, 3, 4),
    (0, 4, 5),
    (0, 5, 1),
    (1, 2, 4),
    (2, 3, 5),
    (3, 4, 1),
    (4, 5, 2),
    (5, 1, 3),
]


def sheet(n, m, twist=False):
    """A rectangle of n times m squares, glued to a ring in both directions. With a
    twist, one of the borders is turned over before it is glued."""

    def corner(i, j):
        if twist and i >= n:
            j = -j
        return (i % n) * m + j % m

    out = []
    for i in range(n):
        for j in range(m):
            a, b = corner(i, j), corner(i + 1, j)
            c, d = corner(i, j + 1), corner(i + 1, j + 1)
            out += [(a, b, d), (a, d, c)]
    return out


def shuffled(triangles, rng):
    """New names for the corners, and everything in another order."""
    names = {
        c: k
        for k, c in enumerate(
            rng.sample(
                sorted({c for t in triangles for c in t}),
                len({c for t in triangles for c in t}),
            )
        )
    }
    out = [tuple(rng.sample([names[c] for c in t], 3)) for t in triangles]
    rng.shuffle(out)
    return out


def joined(first, second):
    """Takes a triangle out of each surface and glues the two holes together."""
    hole, other = first[0], second[0]
    shift = 1 + max(c for t in first for c in t)
    names = {b: a for a, b in zip(hole, other)}
    return first[1:] + [tuple(names.get(c, c + shift) for c in t) for t in second[1:]]


def refined(triangles, rng, steps):
    """Puts new corners into triangles."""
    out = list(triangles)
    new = 1 + max(c for t in out for c in t)
    for k in range(steps):
        a, b, c = out.pop(rng.randrange(len(out)))
        out += [(a, b, new + k), (b, c, new + k), (a, c, new + k)]
    return out


def test_the_number_of_simple_shapes():
    assert euler([(4, 7, 9)]) == 1 and euler(BALL) == 2
    assert euler([(0, 1, 2), (3, 4, 5)]) == 2 and euler([(0, 1, 2), (2, 3, 4)]) == 1
    # An octahedron: each corner is connected with all but the opposite one.
    solid = [(a, b, c) for a in (0, 1) for b in (2, 3) for c in (4, 5)]
    assert euler(solid) == 6 - 12 + 8


def test_which_surfaces_are_closed():
    rng = random.Random(0)
    for surface in (BALL, PLANE, sheet(4, 5), sheet(5, 4, twist=True)):
        assert is_closed(shuffled(surface, rng)) is True
        assert is_closed(shuffled(surface, rng)[1:]) is False


def test_two_balls_that_touch_are_no_surface():
    move = {0: 0, 1: 4, 2: 5, 3: 6}
    second = [tuple(move[c] for c in t) for t in BALL]
    assert is_closed(BALL + second) is False
    # With a whole edge in common, four triangles meet there.
    move = {0: 0, 1: 1, 2: 5, 3: 6}
    assert is_closed(BALL + [tuple(move[c] for c in t) for t in BALL]) is False


def test_the_kind_of_the_classical_surfaces():
    rng = random.Random(1)
    for _ in range(5):
        assert kind(shuffled(BALL, rng)) == ("handles", 0)
        assert kind(shuffled(sheet(4, 5), rng)) == ("handles", 1)
        assert kind(shuffled(PLANE, rng)) == ("crosscaps", 1)
        assert kind(shuffled(sheet(4, 5, twist=True), rng)) == ("crosscaps", 2)


def test_many_handles_glued_together():
    rng = random.Random(2)
    surface = BALL
    for g in range(1, 7):
        surface = joined(shuffled(surface, rng), shuffled(sheet(3, 4), rng))
        assert is_closed(surface) and kind(surface) == ("handles", g)


def test_a_single_crosscap_turns_the_handles():
    # A handle on a surface with one side is worth two crosscaps.
    rng = random.Random(3)
    surface = joined(shuffled(sheet(3, 4), rng), shuffled(PLANE, rng))
    assert kind(surface) == ("crosscaps", 3)
    assert kind(joined(shuffled(surface, rng), shuffled(PLANE, rng))) == (
        "crosscaps",
        4,
    )


def test_finer_triangles_do_not_change_it():
    rng = random.Random(4)
    for surface in (BALL, PLANE, sheet(3, 3), sheet(3, 4, twist=True)):
        fine = refined(surface, rng, 40)
        assert (
            is_closed(fine)
            and euler(fine) == euler(surface)
            and kind(fine) == kind(surface)
        )


def test_twenty_thousand_triangles_in_time():
    large = shuffled(sheet(100, 100), random.Random(5))
    start = time.thread_time()
    assert euler(large) == 0 and is_closed(large) and kind(large) == ("handles", 1)
    assert time.thread_time() - start < 2
