import math
import random

from pytest import approx

from _load import load_solution

mod = load_solution(__file__)
line_line, line_circle, circle_circle = (
    mod.line_line,
    mod.line_circle,
    mod.circle_circle,
)
midpoint, pentagon = mod.midpoint, mod.pentagon


def near(p, q):
    return tuple(p) == approx(tuple(q), rel=1e-9, abs=1e-9)


def random_point(rng):
    return rng.uniform(-5, 5), rng.uniform(-5, 5)


def turned(a, b, p):
    """Positive if p lies to the left of the way from a to b, 0 if it lies on it."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def test_two_lines_meet_in_one_point():
    assert near(line_line((0, 0), (2, 2), (0, 4), (1, 3)), (2, 2))
    rng = random.Random(0)
    for _ in range(50):
        a, b, c, d = (random_point(rng) for _ in range(4))
        p = line_line(a, b, c, d)
        assert abs(turned(a, b, p)) < 1e-7 * (1 + math.dist(a, p))
        assert abs(turned(c, d, p)) < 1e-7 * (1 + math.dist(c, p))


def test_parallel_lines_do_not_meet():
    assert line_line((0, 0), (1, 2), (3, 0), (5, 4)) is None
    assert line_line((0, 1), (0, 2), (3, 7), (3, -1)) is None


def test_a_line_through_a_circle_in_its_direction():
    first, second = line_circle((0, 0), (1, 0), (3, 3), (3, 8))
    assert near(first, (-1, 0)) and near(second, (7, 0))
    first, second = line_circle((1, 0), (0, 0), (3, 3), (3, 8))
    assert near(first, (7, 0)) and near(second, (-1, 0))


def test_a_line_that_misses_the_circle():
    assert line_circle((0, 0), (1, 0), (0, 5), (0, 3)) == []
    assert line_circle((9, 0), (9, 1), (0, 0), (3, 4)) == []


def test_two_circles_meet_on_the_left_first():
    first, second = circle_circle((0, 0), (5, 0), (6, 0), (1, 0))
    assert near(first, (3, 4)) and near(second, (3, -4))
    first, second = circle_circle((6, 0), (1, 0), (0, 0), (5, 0))
    assert near(first, (3, -4)) and near(second, (3, 4))


def test_circles_that_do_not_meet():
    assert circle_circle((0, 0), (1, 0), (5, 0), (6, 0)) == []
    # One inside of the other.
    assert circle_circle((0, 0), (9, 0), (1, 0), (2, 0)) == []


def test_common_points_have_the_right_distances():
    rng = random.Random(1)
    met = 0
    for _ in range(100):
        a, p, b, q = (random_point(rng) for _ in range(4))
        found = circle_circle(a, p, b, q)
        for x in found:
            assert math.dist(a, x) == approx(math.dist(a, p), rel=1e-9)
            assert math.dist(b, x) == approx(math.dist(b, q), rel=1e-9)
        if found:
            met += 1
            assert turned(a, b, found[0]) > 0 > turned(a, b, found[1])
    assert met > 20


def test_the_middle_between_two_points():
    rng = random.Random(2)
    for _ in range(30):
        a, b = random_point(rng), random_point(rng)
        assert near(midpoint(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))


def test_the_pentagon_has_its_corners_at_72_degrees():
    rng = random.Random(3)
    for _ in range(20):
        o, a = random_point(rng), random_point(rng)
        r, start = math.dist(o, a), math.atan2(a[1] - o[1], a[0] - o[0])
        corners = pentagon(o, a)
        assert len(corners) == 5
        for k, corner in enumerate(corners):
            angle = start + math.radians(72 * k)
            want = (o[0] + r * math.cos(angle), o[1] + r * math.sin(angle))
            assert corner == approx(want, rel=1e-8, abs=1e-8), k


def test_constructions_draw_circles_and_lines(monkeypatch):
    drawn = []
    for name in ("line_line", "line_circle", "circle_circle"):
        real = getattr(mod, name)
        monkeypatch.setattr(
            mod, name, lambda *a, real=real, name=name: drawn.append(name) or real(*a)
        )
    midpoint((0, 0), (4, 2))
    assert "circle_circle" in drawn and "line_line" in drawn
    drawn.clear()
    pentagon((0, 0), (1, 0))
    assert drawn.count("circle_circle") >= 3 and "line_circle" in drawn
