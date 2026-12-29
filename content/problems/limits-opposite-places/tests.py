import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
opposite = mod.opposite


def at(read, n, x):
    """The temperature at any place, on the line between two thermometers."""
    i = math.floor(x)
    a, b = read(i % n), read((i + 1) % n)
    return a + (x - i) * (b - a)


def check(read, n):
    """Asks for a place, counts the readings, and measures at both places."""
    calls = []

    def counted(i):
        assert isinstance(i, int) and 0 <= i < n, f"there is no thermometer {i}"
        calls.append(i)
        return read(i)

    x = opposite(counted, n)
    assert isinstance(x, (int, Fraction)) and 0 <= x < Fraction(n, 2), x
    assert at(read, n, x) == at(read, n, x + Fraction(n, 2)), x
    assert len(calls) <= 2 * math.log2(n) + 6, f"{len(calls)} readings"
    return x


def test_six_thermometers_with_one_answer():
    degrees = [12, 16, 18, 20, 24, 16]
    assert check(degrees.__getitem__, 6) == Fraction(9, 5)


def test_the_first_place_is_right_already():
    assert check([5, 9, 5, 1].__getitem__, 4) == 0


def test_only_two_thermometers():
    assert check([10, 20].__getitem__, 2) == Fraction(1, 2)
    assert check([7, 7].__getitem__, 2) == 0


def test_the_answer_lies_at_a_thermometer():
    assert check([0, 3, 9, 3, 3, 1].__getitem__, 6) in (1, Fraction(9, 7))
    assert check([4, 1, 0, 1].__getitem__, 4) == 1


def test_random_weather_around_the_equator():
    rng = random.Random(0)
    for _ in range(300):
        n = 2 * rng.randint(1, 20)
        degrees = [rng.randint(-20, 40) for _ in range(n)]
        check(degrees.__getitem__, n)


def test_temperatures_that_are_fractions():
    rng = random.Random(1)
    for _ in range(50):
        degrees = [Fraction(rng.randint(-99, 99), rng.randint(1, 9)) for _ in range(12)]
        check(degrees.__getitem__, 12)


def test_a_billion_thermometers_with_few_readings():
    n = 10**9
    check(lambda i: abs(i - 123_456_789), n)
    check(lambda i: i * i % 1009 - i * 7 % 500, n)
    # Warm at one place only: nearly everywhere both sides are equal.
    check(lambda i: int(i == 1), n)
    check(lambda i: 1 if i < n // 3 else 0, n)
