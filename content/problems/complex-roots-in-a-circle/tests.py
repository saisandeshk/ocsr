import cmath
import math
import random
import time

from _load import load_solution

mod = load_solution(__file__)
laps, roots_inside, radius_for_all = mod.laps, mod.roots_inside, mod.radius_for_all


def expand(roots, last=1):
    """The coefficients of last * (z - z1) * (z - z2) * ..."""
    c = [last]
    for z in roots:
        c = [a - z * b for a, b in zip([0, *c], [*c, 0])]
    return c


def random_point(rng, r):
    return cmath.rect(r * math.sqrt(rng.random()), rng.uniform(0, math.tau))


def test_a_square_around_zero_in_both_directions():
    assert laps([1, 1j, -1, -1j]) == 1 and laps([1, -1j, -1, 1j]) == -1
    assert type(laps([1, 1j, -1, -1j])) is int


def test_a_line_that_does_not_go_around_zero():
    assert laps([2, 3 + 1j, 4]) == 0 and laps([5]) == 0
    # Around 1, but not around 0; and to and fro across the axis on the left.
    assert laps([1 + 0.5 * z for z in (1, 1j, -1, -1j)]) == 0
    assert laps([-1 + 0.1j, -1 - 0.1j, -2 - 0.1j, -2 + 0.1j]) == 0


def test_a_line_that_goes_around_several_times():
    for n in (-7, -2, 1, 5):
        spiral = [
            cmath.rect(1 + 0.5 * math.sin(k), n * math.tau * k / 100)
            for k in range(100)
        ]
        assert laps(spiral) == n


def test_the_roots_of_z_to_the_n_minus_one():
    for n in range(1, 13):
        f = [-1] + [0] * (n - 1) + [1]
        assert roots_inside(f, 0, 1.1) == n and roots_inside(f, 0, 0.9) == 0
        assert roots_inside(f, 1, 0.2) == 1


def test_a_double_root_counts_twice():
    f = expand([1, 1, 1, -2j])
    assert roots_inside(f, 0.9, 0.5) == 3 and roots_inside(f, -1.5j, 1) == 1
    assert type(roots_inside(f, 0, 9)) is int and roots_inside(f, 0, 9) == 4


def test_a_constant_has_no_roots():
    assert roots_inside([3 - 1j], 0, 10) == 0


def test_random_roots_in_random_circles():
    rng = random.Random(0)
    done = 0
    while done < 40:
        roots = [random_point(rng, 3) for _ in range(rng.randint(1, 12))]
        center, radius = random_point(rng, 2), rng.uniform(0.3, 3)
        away = [abs(z - center) for z in roots]
        if min(abs(d - radius) for d in away) < 0.012 * radius:
            continue
        f = expand(roots, random_point(rng, 5))
        assert roots_inside(f, center, radius) == sum(d < radius for d in away)
        done += 1


def test_roots_close_to_the_circle():
    start = time.thread_time()
    for n in (1, 2, 3):
        cluster = [cmath.rect(1, k / 200) for k in range(n)]
        assert roots_inside(expand([1.011 * z for z in cluster]), 0, 1) == 0
        assert roots_inside(expand([0.989 * z for z in cluster]), 0, 1) == n
    around = [cmath.rect(1, math.tau * k / 12) for k in range(12)]
    assert roots_inside(expand([1.011 * z for z in around]), 0, 1) == 0
    assert roots_inside(expand([0.989 * z for z in around]), 0, 1) == 12
    assert time.thread_time() - start < 2


def test_the_large_circle_contains_all_roots():
    rng = random.Random(1)
    for _ in range(200):
        roots = [
            random_point(rng, rng.choice((0.1, 1, 30)))
            for _ in range(rng.randint(1, 12))
        ]
        f = expand(roots, random_point(rng, 5) + 6)
        r = radius_for_all(f)
        assert max(map(abs, roots)) <= r * (1 + 1e-9)
        assert r <= 2 + 2 * max(abs(c / f[-1]) for c in f)
    # Here the largest root is close to 1 + max: the golden ratio, and 1.9276.
    assert (
        radius_for_all([-1, -1, 1]) >= 1.618033
        and radius_for_all([-1, -1, -1, -1, 1]) > 1.9275
    )
