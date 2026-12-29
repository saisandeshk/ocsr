import math
import random
from fractions import Fraction

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
decode, encode = mod.decode, mod.encode

FORMATS = [(5, 10, np.uint16, np.float16), (8, 23, np.uint32, np.float32)]
FORMATS.append((11, 52, np.uint64, np.float64))


def real(pattern, whole, kind):
    """What the machine takes this pattern for."""
    return np.array(pattern, dtype=whole).view(kind).item()


def test_simple_numbers_in_32_bits():
    known = {0x3F800000: 1, 0xC0200000: Fraction(-5, 2), 0x41200000: 10, 0: 0}
    assert {p: decode(p, 8, 23) for p in known} == known
    assert all(encode(Fraction(v), 8, 23) == p for p, v in known.items())
    assert isinstance(decode(0x3F800000, 8, 23), Fraction)


def test_a_format_that_can_be_written_down():
    # k = 3, n = 2: the bias is 3, and the smallest step 2^-4.
    sixteenths = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 20, 24, 28]
    sixteenths += [32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224]
    assert [decode(p, 3, 2) * 16 for p in range(28)] == sixteenths
    assert [decode(p + 32, 3, 2) * -16 for p in range(28)] == sixteenths


def test_infinity_and_what_is_no_number():
    assert decode(0x7F800000, 8, 23) == math.inf
    assert decode(0xFF800000, 8, 23) == -math.inf
    assert math.isnan(decode(0x7F800001, 8, 23)) and math.isnan(decode(63, 3, 2))


def test_decoding_agrees_with_the_machine():
    rng = random.Random(0)
    for k, n, whole, kind in FORMATS:
        for _ in range(300):
            pattern = rng.getrandbits(1 + k + n)
            mine, theirs = decode(pattern, k, n), real(pattern, whole, kind)
            assert mine == theirs or math.isnan(mine) and math.isnan(theirs)


def test_every_number_of_a_format_comes_back():
    for k, n in [(3, 2), (5, 10), (4, 3), (2, 1)]:
        for pattern in range((1 << k) - 1 << n):
            assert encode(decode(pattern, k, n), k, n) == pattern


def test_halves_go_to_the_even_side():
    odd = [16_777_217, 16_777_219, 33_554_434]
    got = [decode(encode(Fraction(v), 8, 23), 8, 23) for v in odd]
    assert got == [16_777_216, 16_777_220, 33_554_432]


def test_rounding_agrees_with_numpy():
    rng = random.Random(1)
    for _ in range(3000):
        value = math.ldexp(rng.choice([-1, 1]) * rng.random(), rng.randint(-155, 129))
        for k, n, whole, kind in FORMATS[:2]:
            with np.errstate(over="ignore", under="ignore"):
                want = int(np.array(kind(value)).view(whole))
            assert encode(Fraction(value), k, n) == want, value


def test_a_carry_leads_into_the_next_exponent():
    assert decode(encode(Fraction(2047, 1024), 8, 3), 8, 3) == 2
    assert encode(Fraction(4) - Fraction(1, 1000), 3, 2) == encode(Fraction(4), 3, 2)


def test_small_numbers_have_fewer_digits():
    # In the format (3, 2), all numbers below 1/4 are multiples of 1/16.
    values = [Fraction(5, 64), Fraction(7, 64), Fraction(3, 32), Fraction(5, 32)]
    assert [encode(v, 3, 2) for v in values] == [1, 2, 2, 2]
    assert encode(Fraction(1, 32), 3, 2) == 0 and encode(Fraction(33, 1024), 3, 2) == 1
    assert encode(Fraction(-1, 1000), 3, 2) == 0b100000


def test_too_large_becomes_infinite():
    # The largest number is 14.
    # The next one would be 16, and the middle 15 is even there.
    values = [Fraction(14), Fraction(1499, 100), Fraction(15), Fraction(10**9)]
    assert [encode(v, 3, 2) for v in values] == [27, 27, 28, 28]
    assert decode(encode(Fraction(-100), 3, 2), 3, 2) == -math.inf


def test_a_result_that_a_detour_over_a_double_would_get_wrong():
    # A little more than the middle: a double cannot see it and would round down.
    value = Fraction(2**24 + 1) + Fraction(1, 2**60)
    assert decode(encode(value, 8, 23), 8, 23) == 2**24 + 2
