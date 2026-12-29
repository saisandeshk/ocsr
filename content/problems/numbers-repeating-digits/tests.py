from fractions import Fraction
from math import gcd

from _load import load_solution

mod = load_solution(__file__)
digits, fraction = mod.digits, mod.fraction


def shortest_cycle(q, base):
    """The length of the cycle, from powers of the base: the part of q that has no
    factor in common with the base divides base**c - 1."""
    while gcd(q, base) > 1:
        q //= gcd(q, base)
    if q == 1:
        return 0
    c, power = 1, base % q
    while power != 1:
        c, power = c + 1, power * base % q
    return c


def test_digits_that_end():
    assert digits(1, 4) == ([2, 5], []) and digits(3, 8) == ([3, 7, 5], [])
    assert digits(0, 7) == ([], []) and digits(1, 100) == ([0, 1], [])


def test_digits_that_repeat_at_once():
    assert digits(1, 3) == ([], [3]) and digits(1, 7) == ([], [1, 4, 2, 8, 5, 7])
    assert digits(1, 11) == ([], [0, 9])


def test_a_start_before_the_repetition():
    assert digits(1, 6) == ([1], [6]) and digits(23, 55) == ([4], [1, 8])
    assert digits(1, 28) == ([0, 3], [5, 7, 1, 4, 2, 8])
    assert digits(2, 12) == ([1], [6])


def test_equal_digits_are_not_a_repetition_yet():
    # 0.1123123123...: after two ones the digits go on differently.
    p, q = Fraction(11, 100).numerator, Fraction(11, 100).denominator
    assert digits(p, q) == ([1, 1], [])
    x = Fraction(1, 10) + Fraction(123, 9990)
    assert digits(x.numerator, x.denominator) == ([1], [1, 2, 3])


def test_other_bases_have_other_digits():
    assert digits(1, 10, base=2) == ([0], [0, 0, 1, 1])
    assert digits(1, 3, base=3) == ([1], [])
    assert digits(15, 16, base=16) == ([15], []) and digits(2, 3, base=16) == ([], [10])


def test_the_cycle_is_as_short_as_possible():
    for base in (2, 10, 12):
        for q in range(2, 120):
            start, cycle = digits(1, q, base=base)
            assert len(cycle) == shortest_cycle(q, base), (q, base)
            assert not start or not cycle or start[-1] != cycle[-1]


def test_lists_become_exact_fractions():
    assert fraction([1], [6]) == Fraction(1, 6)
    assert fraction([2, 5], []) == Fraction(1, 4) and fraction([], []) == 0
    assert fraction([0, 3], [5, 7, 1, 4, 2, 8]) == Fraction(1, 28)
    assert fraction([0], [0, 0, 1, 1], base=2) == Fraction(1, 10)


def test_nine_repeated_is_one():
    assert fraction([], [9]) == 1 and fraction([4], [9]) == Fraction(1, 2)
    assert fraction([], [1], base=2) == 1 and fraction([], [9], base=16) == Fraction(
        3, 5
    )


def test_lists_that_are_longer_than_necessary():
    assert fraction([1, 6, 6], [6, 6]) == Fraction(1, 6)
    assert fraction([5, 0], [0]) == Fraction(1, 2)


def test_there_and_back_again():
    for base in (2, 7, 10, 16):
        for q in range(1, 60):
            for p in range(0, q, 3):
                assert fraction(*digits(p, q, base=base), base=base) == Fraction(p, q)
