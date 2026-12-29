import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
area, on_edge, inside = mod.area, mod.on_edge, mod.inside


def count(corners):
    """Looks at every point: how many lie on the edge, and how many inside."""
    sides = list(zip(corners, corners[1:] + corners[:1]))
    xs, ys = zip(*corners)
    edge = inner = 0
    for x in range(min(xs), max(xs) + 1):
        for y in range(min(ys), max(ys) + 1):
            crossed = False
            for (px, py), (qx, qy) in sides:
                turn = (qx - px) * (y - py) - (qy - py) * (x - px)
                if (
                    turn == 0
                    and min(px, qx) <= x <= max(px, qx)
                    and min(py, qy) <= y <= max(py, qy)
                ):
                    edge += 1
                    break
                # A ray to the right crosses the side.
                if (py > y) != (qy > y) and (turn > 0) == (qy > py):
                    crossed = not crossed
            else:
                inner += crossed
    return edge, inner


def star(rng, n, size):
    """A field without crossings: its corners stand around a point by their angle."""
    while True:
        points = {
            (rng.randint(-size, size), rng.randint(-size, size)) for _ in range(n)
        }
        points = [p for p in points if p != (0, 0)]
        angles = sorted((math.atan2(y, x), x, y) for x, y in points)
        gaps = [b[0] - a[0] for a, b in zip(angles, angles[1:])]
        around = 2 * math.pi - (angles[-1][0] - angles[0][0])
        if len(points) > 2 and min(gaps) > 1e-9 and max(*gaps, around) < 3:
            return [(x, y) for _, x, y in angles]


def test_a_rectangle_by_hand():
    field = [(1, 1), (5, 1), (5, 4), (1, 4)]
    assert (area(field), on_edge(field), inside(field)) == (12, 14, 6)


def test_an_area_with_a_half():
    field = [(0, 0), (1, 0), (0, 1)]
    assert area(field) == Fraction(1, 2) and isinstance(area(field), Fraction)
    assert on_edge(field) == 3 and inside(field) == 0


def test_the_direction_and_the_beginning_do_not_matter():
    field = [(0, 0), (7, 1), (5, 6), (4, 2), (-3, 5)]
    want = area(field), on_edge(field), inside(field)
    for k in range(5):
        for walk in (field[k:] + field[:k], (field[k:] + field[:k])[::-1]):
            assert (area(walk), on_edge(walk), inside(walk)) == want


def test_slanted_sides_have_points_between_their_ends():
    assert on_edge([(0, 0), (6, 4), (0, 4)]) == 2 + 6 + 4
    assert on_edge([(0, 0), (5, 3), (-2, 7)]) == 1 + 1 + 1
    assert on_edge([(0, 0), (-6, -9), (3, -9)]) == 3 + 9 + 3


def test_a_corner_in_the_middle_of_a_side():
    field = [(0, 0), (2, 0), (4, 0), (4, 4), (0, 4)]
    assert (area(field), on_edge(field), inside(field)) == (16, 16, 9)


def test_random_fields_agree_with_counting():
    rng = random.Random(0)
    for _ in range(40):
        field = star(rng, rng.randint(4, 12), 9)
        assert (on_edge(field), inside(field)) == count(field), field


def test_a_comb_with_many_dents():
    comb = [(0, 0), (12, 0)]
    for x in range(12, 0, -2):
        comb += [(x, 5), (x - 1, 1)]
    comb += [(0, 5)]
    assert (on_edge(comb), inside(comb)) == count(comb)


def test_fields_that_nobody_could_count():
    n = 10**12
    field = [(-n, -n), (n, -n), (n, n), (-n, n)]
    assert area(field) == 4 * n * n and on_edge(field) == 8 * n
    assert inside(field) == (2 * n - 1) ** 2
    assert type(inside(field)) is int and type(on_edge(field)) is int
