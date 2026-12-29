import math
import random
from decimal import Decimal, getcontext

from _load import load_solution

mod = load_solution(__file__)
roots, rise, area = mod.roots, mod.rise, mod.area

getcontext().prec = 120


def close(found, want):
    """Compares with a value of 120 digits."""
    return abs(Decimal(found) - want) <= abs(want) * Decimal("1e-14")


def long_roots(a, b, c):
    a, b, c = Decimal(a), Decimal(b), Decimal(c)
    root = (b * b - 4 * a * c).sqrt()
    return sorted([(-b - root) / (2 * a), (-b + root) / (2 * a)])


def long_area(a, b, c):
    a, b, c = Decimal(a), Decimal(b), Decimal(c)
    s = (a + b + c) / 2
    return (s * (s - a) * (s - b) * (s - c)).sqrt()


def check_roots(a, b, c):
    found, want = roots(a, b, c), long_roots(a, b, c)
    assert len(found) == 2 and all(map(close, found, want)), (a, b, c, found)


def test_equations_with_small_numbers():
    assert tuple(roots(1, -3, 2)) == (1, 2) and tuple(roots(-1, 1, 6)) == (-2, 3)
    assert tuple(roots(2, 0, -8)) == (-2, 2)


def test_solutions_of_very_different_size():
    for b in (1e8, -1e8, 1e5, -1e12, 123456.789):
        for c in (1.0, -1.0, 1e-3):
            check_roots(1.0, b, c)
            check_roots(-3.0, b, c)


def test_random_equations_of_all_kinds():
    rng = random.Random(0)
    for _ in range(500):
        x = rng.choice((1, -1)) * 10 ** rng.uniform(-9, 9)
        y = x * rng.choice((1, -1)) * 10 ** rng.uniform(0.3, 12)
        a = rng.choice((1, -1)) * 10 ** rng.uniform(-3, 3)
        check_roots(a, -a * (x + y), a * x * y)


def test_the_rise_of_tiny_angles():
    for k in range(1, 150):
        x = Decimal(1.7 * 10.0**-k)
        # The first terms of the series are enough: the next one is below x ** 40.
        want, term = Decimal(0), Decimal(-1)
        for n in range(1, 21):
            term *= -x * x / ((2 * n - 1) * 2 * n)
            want += term
        assert close(rise(float(x)), want) and close(rise(-float(x)), want)


def test_the_rise_of_large_angles():
    assert math.isclose(rise(math.pi / 2), 1, rel_tol=1e-14)
    assert math.isclose(rise(math.pi / 3), 0.5, rel_tol=1e-14)
    assert math.isclose(rise(3.0), 1.9899924966004454, rel_tol=1e-14)


def test_ordinary_triangles_in_any_order():
    assert area(3, 4, 5) == area(5, 3, 4) == area(4, 5, 3) == 6
    rng = random.Random(1)
    for _ in range(200):
        x, y = rng.uniform(1, 9), rng.uniform(1, 9)
        z = rng.uniform(abs(x - y) + 0.01, x + y - 0.01)
        assert close(area(x, y, z), long_area(x, y, z))


def test_triangles_as_thin_as_needles():
    rng = random.Random(2)
    done = 0
    while done < 200:
        a = rng.uniform(1, 1e5)
        if rng.random() < 0.5:
            # One short side and two long ones.
            b = a - rng.random() * 1e-9
            c = (a - b) * (1 + 10 ** rng.uniform(-6, 1)) + 1e-13
        else:
            # Two sides that lie nearly on the third.
            b = a * rng.uniform(0.5, 0.9)
            c = (a - b) * (1 + 10 ** rng.uniform(-12, -8))
        if Decimal(b) + Decimal(c) > Decimal(a) and max(b, c) <= a:
            sides = [a, b, c]
            rng.shuffle(sides)
            assert close(area(*sides), long_area(a, b, c)), sides
            done += 1
