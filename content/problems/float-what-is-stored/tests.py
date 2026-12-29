import math
import random
import struct
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
exact, nearest, add = mod.exact, mod.nearest, mod.add


def pattern(x):
    return int.from_bytes(struct.pack("<d", x), "little")


def some_floats(seed, count):
    rng = random.Random(seed)
    return [
        rng.choice((1, -1)) * math.ldexp(1 + rng.random(), rng.randint(-60, 60))
        for _ in range(count)
    ]


def test_the_values_of_known_numbers():
    assert exact(pattern(1.0)) == 1 and exact(pattern(-2.5)) == Fraction(-5, 2)
    assert exact(0) == 0 and exact(pattern(2.0**-900)) == Fraction(1, 2**900)
    assert exact(pattern(0.1)) == Fraction(3602879701896397, 36028797018963968)


def test_the_values_of_many_floats():
    for x in some_floats(0, 300):
        assert exact(pattern(x)) == Fraction(x)


def test_stored_numbers_find_themselves():
    for x in some_floats(1, 200) + [0.0, 1.0, 2.0**1000, 2.0**-1000, -(2.0**53)]:
        assert nearest(Fraction(x)) == pattern(x)


def test_fractions_go_to_the_closest_neighbor():
    rng = random.Random(2)
    for _ in range(300):
        x = Fraction(rng.randint(-(10**9), 10**9), rng.randint(1, 10**9))
        found = nearest(x)
        # Division of two whole numbers is rounded correctly by the machine.
        assert found == pattern(x.numerator / x.denominator), x


def test_exactly_in_the_middle_the_even_one():
    one = pattern(1.0)
    step = Fraction(1, 2**52)
    assert nearest(1 + step / 2) == one and nearest(1 + 3 * step / 2) == one + 2
    assert nearest(1 + step / 2 + Fraction(1, 10**60)) == one + 1
    assert nearest(-(1 + 3 * step / 2)) == pattern(-1.0) + 2


def test_rounding_up_to_the_next_power():
    assert nearest(2 - Fraction(1, 10**30)) == pattern(2.0)
    assert nearest(Fraction(2**60 - 1)) == pattern(2.0**60)
    assert nearest(Fraction(10**300, 3)) == pattern(10**300 / 3)


def test_the_sum_as_the_processor_makes_it():
    a, b = some_floats(3, 500), some_floats(4, 500)
    for x, y in list(zip(a, b)) + [
        (0.1, 0.2),
        (2.0**53, 1.0),
        (1.0, 2.0**-53),
        (1e16, 1.0),
    ]:
        assert add(pattern(x), pattern(y)) == pattern(x + y), (x, y)


def test_a_sum_of_opposite_numbers():
    for x in some_floats(5, 20):
        assert add(pattern(x), pattern(-x)) == 0 and add(pattern(x), 0) == pattern(x)
        near = math.nextafter(x, math.inf)
        assert add(pattern(near), pattern(-x)) == pattern(near - x)
