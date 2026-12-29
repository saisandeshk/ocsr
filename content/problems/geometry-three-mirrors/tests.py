import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
reflect, mirrors, kind = mod.reflect, mod.mirrors, mod.kind

F = Fraction
# Turns with a cosine and a sine that are fractions: from 3, 4, 5 and 5, 12, 13.
TURNS = [
    (F(3, 5), F(4, 5)),
    (F(-4, 5), F(3, 5)),
    (F(5, 13), F(-12, 13)),
    (F(0), F(1)),
    (F(-1), F(0)),
]


def move(points, cos=1, sin=0, over=False, by=(0, 0)):
    """The points, first turned over at the x axis, then turned, then shifted."""
    out = []
    for x, y in points:
        y = -y if over else y
        out.append((cos * x - sin * y + by[0], sin * x + cos * y + by[1]))
    return out


def random_triangle(rng):
    while True:
        a, b, c = [(rng.randint(-6, 6), rng.randint(-6, 6)) for _ in range(3)]
        if (b[0] - a[0]) * (c[1] - a[1]) != (b[1] - a[1]) * (c[0] - a[0]):
            return [a, b, c]


def carried(points, used):
    for p, q in used:
        assert tuple(p) != tuple(q), "a mirror needs two different points"
        # The image, computed here once more from the foot of the perpendicular.
        n = q[0] - p[0], q[1] - p[1]
        level = F(q[0] ** 2 + q[1] ** 2 - p[0] ** 2 - p[1] ** 2, 2)
        size = n[0] ** 2 + n[1] ** 2
        off = [F(x * n[0] + y * n[1] - level) / size for x, y in points]
        points = [
            (x - 2 * t * n[0], y - 2 * t * n[1]) for (x, y), t in zip(points, off)
        ]
    return points


def test_mirrors_at_the_axes():
    assert reflect((3, 5), ((-1, 0), (1, 0))) == (-3, 5)
    assert reflect((3, 5), ((0, 0), (0, 4))) == (3, -1)


def test_a_slanted_mirror_with_exact_results():
    x = reflect((3, 1), ((0, 0), (1, 2)))
    assert x == (2, -1)
    assert reflect((1, 0), ((0, 0), (2, 3))) == (F(31, 13), F(27, 13))
    assert all(
        isinstance(c, (int, Fraction)) for c in reflect((1, 0), ((0, 0), (2, 3)))
    )


def test_a_mirror_exchanges_its_two_points():
    rng = random.Random(0)
    for _ in range(50):
        p, q, x = random_triangle(rng)
        assert reflect(p, (p, q)) == q and reflect(q, (p, q)) == p
        assert reflect(reflect(x, (p, q)), (p, q)) == x


def test_nothing_has_moved():
    t = [(0, 0), (2, 0), (0, 1)]
    assert mirrors(t, list(t)) == [] and kind(t, list(t)) == "nothing"


def test_one_mirror_is_enough_for_a_reflection():
    rng = random.Random(1)
    for _ in range(50):
        t, (p, q, _) = random_triangle(rng), random_triangle(rng)
        after = carried(t, [(p, q)])
        assert len(mirrors(t, after)) == 1 and kind(t, after) == "mirror"
        assert carried(t, mirrors(t, after)) == after


def test_a_shift_takes_two_mirrors():
    t = [(0, 0), (4, 1), (1, 3)]
    for by in ((5, 0), (0, -2), (F(1, 3), 7)):
        after = move(t, by=by)
        assert len(mirrors(t, after)) == 2 and kind(t, after) == "shift"
        assert carried(t, mirrors(t, after)) == after


def test_a_turn_takes_two_mirrors():
    rng = random.Random(2)
    for cos, sin in TURNS:
        for by in ((0, 0), (3, -2)):
            t = random_triangle(rng)
            after = move(t, cos, sin, by=by)
            used = mirrors(t, after)
            assert len(used) == 2 and carried(t, used) == after
            assert kind(t, after) == "turn"


def test_a_turn_around_a_corner():
    t = [(0, 0), (4, 1), (1, 3)]
    after = move(t, 0, 1)
    assert after[0] == (0, 0) and len(mirrors(t, after)) == 2
    assert kind(t, after) == "turn"


def test_footsteps_take_three_mirrors():
    t = [(0, 1), (3, 1), (3, 2)]
    after = move(t, over=True, by=(4, 0))
    assert len(mirrors(t, after)) == 3 and kind(t, after) == "glide"
    assert carried(t, mirrors(t, after)) == after
    # Without the shift along the mirror it is a mirror.
    assert kind(t, move(t, over=True, by=(0, 6))) == "mirror"


def test_random_moves_need_at_most_three():
    rng = random.Random(3)
    kinds = set()
    for _ in range(200):
        t = random_triangle(rng)
        cos, sin = rng.choice([(1, 0), *TURNS])
        over, by = rng.random() < 0.5, (rng.randint(-3, 3), rng.randint(-3, 3))
        after = move(t, cos, sin, over, by)
        used = mirrors(t, after)
        assert len(used) <= 3 and carried(t, used) == after
        assert len(used) % 2 == over
        kinds.add(kind(t, after))
    assert {"mirror", "shift", "turn", "glide"} <= kinds
