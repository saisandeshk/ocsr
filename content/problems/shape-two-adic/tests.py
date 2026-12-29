import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
is_distance, size, digits = mod.is_distance, mod.size, mod.digits


def some_fractions(rng, count, most=200):
    return [
        Fraction(rng.randint(-most, most), rng.randint(1, most)) for _ in range(count)
    ]


def test_the_size_of_powers_and_others():
    assert size(8, 2) == Fraction(1, 8) and size(Fraction(1, 8), 2) == 8
    assert size(12, 2) == Fraction(1, 4) and size(12, 3) == Fraction(1, 3)
    assert size(12, 5) == 1 and size(0, 7) == 0 and size(-9, 3) == Fraction(1, 9)


def test_the_size_of_a_product():
    rng = random.Random(0)
    for p in (2, 3, 7):
        for x, y in zip(some_fractions(rng, 100), some_fractions(rng, 100)):
            assert size(x * y, p) == size(x, p) * size(y, p)
            assert size(x + y, p) <= max(size(x, p), size(y, p))


def test_all_sizes_together_give_one():
    # The usual size times all the others is 1, for every fraction except 0.
    rng = random.Random(1)
    primes = [p for p in range(2, 200) if all(p % k for k in range(2, p))]
    for x in some_fractions(rng, 30):
        if x:
            total = abs(x)
            for p in primes:
                total *= size(x, p)
            assert total == 1


def test_which_functions_are_distances():
    rng = random.Random(2)
    points = list(set(some_fractions(rng, 25)))
    assert is_distance(points, lambda x, y: abs(x - y)) is True
    assert is_distance(points, lambda x, y: size(x - y, 5)) is True
    assert is_distance(points, lambda x, y: int(x != y)) is True


def test_each_law_can_be_broken():
    points = [0, 1, 2, 5]
    assert is_distance(points, lambda x, y: (x - y) ** 2) is False
    assert is_distance(points, lambda x, y: 0) is False
    assert is_distance(points, lambda x, y: 1) is False
    assert is_distance(points, lambda x, y: max(x - y, 0) + 7 * max(y - x, 0)) is False
    assert is_distance(points, lambda x, y: -abs(x - y)) is False
    # Only one detour is too short.
    roads = {(0, 1): 1, (1, 2): 1, (2, 5): 1, (0, 2): 2, (1, 5): 2, (0, 5): 4}
    d = lambda x, y: 0 if x == y else roads[min(x, y), max(x, y)]  # noqa: E731
    assert is_distance(points, d) is False
    roads[0, 5] = 3
    assert is_distance(points, d) is True


def test_negative_numbers_as_a_computer_stores_them():
    for x in (-1, -5, -128, 0, 1, 77, 127):
        byte = x.to_bytes(1, "little", signed=True)[0]
        assert list(digits(x, 2, 8)) == [byte >> k & 1 for k in range(8)]


def test_the_digits_of_a_fraction():
    # Modulo p ** n, the digits are those of numerator times reciprocal.
    rng = random.Random(3)
    for p in (2, 3, 5, 11):
        for x in some_fractions(rng, 40):
            if x.denominator % p == 0:
                continue
            n = rng.randint(1, 200)
            found = list(digits(x, p, n))
            value = sum(c * p**k for k, c in enumerate(found))
            assert len(found) == n and all(0 <= c < p for c in found)
            assert value == x.numerator * pow(x.denominator, -1, p**n) % p**n


def test_the_digits_come_closer_and_closer():
    x = Fraction(-22, 7)
    found = digits(x, 3, 30)
    for n in range(1, 31):
        near = sum(c * 3**k for k, c in enumerate(found[:n]))
        assert size(x - near, 3) <= Fraction(1, 3**n)
