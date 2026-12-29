from fractions import Fraction
from itertools import combinations_with_replacement

from _load import load_solution

mod = load_solution(__file__)
angle, corners = mod.angle, mod.corners


def by_trying(degrees, largest):
    """All ways with tiles of at most so many corners. The last tile is computed."""
    ways = set()
    for tiles in range(1, 7):
        for first in combinations_with_replacement(range(3, largest + 1), tiles - 1):
            # The parts of a turn: 1/2 - 1/n for each tile.
            rest = Fraction(degrees, 360) - sum(Fraction(1, 2) - Fraction(1, n)
                                                for n in first)
            if 0 < rest < Fraction(1, 2):
                n = 1 / (Fraction(1, 2) - rest)
                if n.denominator == 1 and n >= max(first, default=3):
                    ways.add((*first, int(n)))
    return sorted(ways)


def test_the_angles_are_exact():
    assert [angle(n) for n in (3, 4, 5, 6, 8)] == [60, 90, 108, 120, 135]
    assert angle(7) == Fraction(900, 7) and isinstance(angle(7), Fraction)


def test_three_floors_with_one_kind_of_tile():
    alone = [way for way in corners(360) if len(set(way)) == 1]
    assert alone == [(3,) * 6, (4,) * 4, (6,) * 3]


def test_there_are_seventeen_ways_around_a_corner():
    ways = corners(360)
    assert len(ways) == 17 and ways == sorted(ways)
    assert (4, 8, 8) in ways and (5, 5, 10) in ways and (3, 7, 42) in ways


def test_every_way_fills_the_full_turn():
    for way in corners(360):
        assert list(way) == sorted(way)
        # Walk around: each tile takes half a turn, less one n-th.
        assert sum(Fraction(n - 2, 2 * n) for n in way) == 1


def test_along_a_straight_wall():
    assert corners(180) == [(3, 3, 3), (3, 6), (4, 4)]


def test_an_angle_of_a_single_tile():
    assert corners(108) == [(5,)] and corners(60) == [(3,)]
    assert corners(144) == [(10,)] and corners(179) == [(360,)]


def test_angles_that_nothing_fills():
    assert corners(1) == [] and corners(59) == [] and corners(100) == []


def test_the_search_misses_nothing():
    for degrees in (120, 150, 210, 240, 270, 300, 360):
        assert corners(degrees) == by_trying(degrees, 14), degrees
