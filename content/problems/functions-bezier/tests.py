import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
point, split, polyline = mod.point, mod.split, mod.polyline

F = Fraction


def by_weights(control, t):
    """The point as a weighted mean of the control points."""
    n = len(control) - 1
    w = [math.comb(n, k) * t**k * (1 - t) ** (n - k) for k in range(n + 1)]
    return tuple(sum(a * p[i] for a, p in zip(w, control)) for i in (0, 1))


def random_curve(rng, n):
    return [(rng.randint(-9, 9), rng.randint(-9, 9)) for _ in range(n)]


def away(p, corners):
    """The distance of a point from a line with corners, looked for in small steps."""
    best = math.inf
    for a, b in zip(corners, corners[1:]):
        low, high = 0.0, 1.0
        for _ in range(60):  # the distance has one minimum along a segment
            u, v = low + (high - low) / 3, high - (high - low) / 3
            at = [
                math.dist(p, (a[0] + s * (b[0] - a[0]), a[1] + s * (b[1] - a[1])))
                for s in (u, v)
            ]
            low, high = (low, v) if at[0] < at[1] else (u, high)
        best = min(best, *at)
    return best


def test_two_control_points_are_a_straight_line():
    assert tuple(point([(0, 0), (4, 8)], F(1, 4))) == (1, 2)


def test_the_middle_of_three_control_points():
    assert tuple(point([(0, 0), (2, 4), (4, 0)], F(1, 2))) == (2, 2)


def test_the_ends_of_the_curve_are_the_outer_points():
    curve = [(1, 2), (5, 5), (-3, 0), (7, 1)]
    assert tuple(point(curve, 0)) == (1, 2) and tuple(point(curve, 1)) == (7, 1)
    assert curve == [(1, 2), (5, 5), (-3, 0), (7, 1)]


def test_points_are_exact_weighted_means():
    rng = random.Random(0)
    for _ in range(100):
        curve, t = random_curve(rng, rng.randint(2, 8)), F(rng.randint(0, 12), 12)
        assert tuple(point(curve, t)) == by_weights(curve, t)


def test_the_two_parts_are_the_same_curve():
    rng = random.Random(1)
    for _ in range(40):
        curve, t = random_curve(rng, rng.randint(2, 8)), F(rng.randint(1, 6), 7)
        left, right = split(curve, t)
        assert len(left) == len(right) == len(curve) and tuple(left[-1]) == tuple(
            right[0]
        )
        for u in (0, F(1, 5), F(2, 3), 1):
            assert by_weights(left, u) == by_weights(curve, u * t)
            assert by_weights(right, u) == by_weights(curve, t + u * (1 - t))


def test_a_straight_curve_needs_two_points():
    assert [tuple(p) for p in polyline([(0, 0), (1, 1), (3, 3)], 1e-9)] == [
        (0, 0),
        (3, 3),
    ]


def test_the_lines_stay_close_to_the_curve():
    rng = random.Random(2)
    for tolerance in (1, 0.1, 0.01):
        for n in (3, 4, 6):
            curve = random_curve(rng, n)
            corners = polyline(curve, tolerance)
            assert tuple(corners[0]) == curve[0] and tuple(corners[-1]) == curve[-1]
            for k in range(41):
                assert away(by_weights(curve, k / 40), corners) <= tolerance * 1.0001


def test_a_loop_that_ends_where_it_begins():
    loop = [(0, 0), (6, 6), (-6, 6), (0, 0)]
    corners = polyline(loop, 0.01)
    assert len(corners) > 5
    assert max(away(by_weights(loop, k / 50), corners) for k in range(51)) <= 0.0101


def test_control_points_behind_the_end_are_noticed():
    # All control points lie on one line, but the pen goes beyond the end and back.
    curve = [(0, 0), (9, 0), (1, 0)]
    corners = polyline(curve, 0.01)
    assert max(x for x, _ in corners) > 4.7


def test_a_control_point_exactly_as_far_as_the_tolerance_needs_no_cut():
    assert polyline([(0, 0), (1, 1), (2, 0)], 1) == [(0, 0), (2, 0)]
    assert len(polyline([(0, 0), (1, 1), (2, 0)], 0.99)) == 3


def test_no_more_cuts_than_needed():
    curve = [(0, 0), (1, 3), (4, 3), (5, 0)]
    numbers = [len(polyline(curve, 4.0**-k)) for k in range(3, 8)]
    assert all(b <= 2 * a for a, b in zip(numbers, numbers[1:])) and numbers[-1] <= 260
