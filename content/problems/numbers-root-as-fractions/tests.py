import time
from decimal import Decimal, localcontext
from fractions import Fraction
from math import isqrt

import pytest

from _load import load_solution

mod = load_solution(__file__)
terms, fractions_of, riddle = mod.terms, mod.fractions_of, mod.riddle


def by_decimals(n, count):
    """The terms from the root itself, with 200 digits."""
    with localcontext() as c:
        c.prec = 200
        x, found = Decimal(n).sqrt(), []
        for _ in range(count):
            whole = int(x)
            found.append(whole)
            x = 1 / (x - whole)
        return found


def from_behind(ts):
    """A continued fraction, computed from its last term."""
    x = Fraction(ts[-1])
    for a in reversed(ts[:-1]):
        x = a + 1 / x
    return x


def test_the_root_of_two_by_hand():
    assert terms(2, 1) == [1] and terms(2, 5) == [1, 2, 2, 2, 2]
    assert fractions_of([1, 2, 2, 2]) == [(1, 1), (3, 2), (7, 5), (17, 12)]


def test_the_terms_agree_with_many_digits():
    for n in range(2, 130):
        if isqrt(n) ** 2 != n:
            assert terms(n, 40) == by_decimals(n, 40), n


def test_a_root_for_which_floats_are_too_coarse():
    n = 10**30 + 1
    assert terms(n, 3) == [10**15, 2 * 10**15, 2 * 10**15]


def test_each_fraction_agrees_with_the_way_from_behind():
    for ts in ([3, 7, 15, 1, 292], [0, 1, 1, 2, 2, 5], [4, 1, 1, 9], [6]):
        want = [from_behind(ts[: k + 1]) for k in range(len(ts))]
        got = fractions_of(ts)
        assert [Fraction(p, q) for p, q in got] == want
        assert got == [(f.numerator, f.denominator) for f in want]


def test_no_smaller_denominator_comes_closer():
    with localcontext() as c:
        c.prec = 50
        for n in (2, 7, 13):
            root = Decimal(n).sqrt()
            for p, q in fractions_of(terms(n, 7))[1:]:
                off = abs(root - Decimal(p) / q)
                for b in range(1, q):
                    a = int(root * b + Decimal("0.5"))
                    assert abs(root - Decimal(a) / b) > off, (n, p, q, a, b)


def test_small_riddles_agree_with_trying():
    for n in range(2, 60):
        if isqrt(n) ** 2 == n or n in (46, 53):
            continue
        y = next(
            y for y in range(1, 3000) if isqrt(n * y * y + 1) ** 2 == n * y * y + 1
        )
        assert riddle(n) == (isqrt(n * y * y + 1), y), n


def test_the_riddle_of_fermat():
    assert riddle(61) == (1766319049, 226153980)
    assert riddle(109)[0] == 158070671986249


def test_every_riddle_up_to_a_thousand_is_solved():
    start = time.thread_time()
    for n in range(2, 1001):
        if isqrt(n) ** 2 != n:
            x, y = riddle(n)
            assert y > 0 and x * x - n * y * y == 1
    assert time.thread_time() - start < 3


def test_squares_are_refused():
    for f in (lambda n: terms(n, 3), riddle):
        for n in (0, 1, 4, 144, 10**30):
            with pytest.raises(ValueError):
                f(n)
