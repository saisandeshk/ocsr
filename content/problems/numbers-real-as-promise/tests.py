import random
from fractions import Fraction
from math import log2

from _load import load_solution

mod = load_solution(__file__)
rational, root, add = mod.rational, mod.root, mod.add
times, less = mod.times, mod.less

HALF = Fraction(1, 2)


def shaky(q, seed=0, asked=None):
    """The number q, as wrong as the promise allows, now above and now below."""
    rng = random.Random(seed)

    def x(n):
        assert isinstance(n, int) and n >= 0
        if asked is not None:
            asked.append(n)
        return q + rng.choice([-1, 1]) * HALF**n

    return x


def keeps(x, q, steps=range(60)):
    """Whether a real number stays within its promise around the fraction q."""
    for n in steps:
        got = x(n)
        assert isinstance(got, Fraction), type(got)
        assert abs(got - q) <= HALF**n, n
    return True


def is_root(x, q, steps):
    """Whether x(n) is within 2**-n of the root of q, by comparing squares."""
    for n in steps:
        low, high = x(n) - HALF**n, x(n) + HALF**n
        assert high >= 0 and high**2 >= q and (low <= 0 or low**2 <= q), n
    return True


def test_a_fraction_is_a_real_number():
    assert keeps(rational(Fraction(22, 7)), Fraction(22, 7))
    assert keeps(rational(-3), Fraction(-3))


def test_roots_of_whole_numbers_and_of_fractions():
    for q in (2, 3, 10**20 + 1, Fraction(1, 3), Fraction(7, 10**9), Fraction(10**9, 7)):
        assert is_root(root(q), q, [*range(40), 300])


def test_roots_that_are_fractions():
    assert keeps(root(0), Fraction(0)) and keeps(root(49), Fraction(7))
    assert keeps(root(Fraction(9, 16)), Fraction(3, 4))


def test_a_sum_keeps_the_promise():
    p, q = Fraction(1, 3), Fraction(-22, 7)
    for seed in range(20):
        assert keeps(add(shaky(p, seed), shaky(q, seed + 50)), p + q)


def test_a_product_keeps_the_promise():
    pairs = [(Fraction(1, 3), Fraction(-22, 7)), (Fraction(1000, 3), Fraction(999, 7)),
             (Fraction(0), Fraction(12345)), (Fraction(-50), Fraction(1, 1000)),
             (Fraction(0), Fraction(0)), (Fraction(3, 2), Fraction(3, 2)),
             (Fraction(-1000), Fraction(1000))]
    for p, q in pairs:
        for seed in range(20):
            assert keeps(times(shaky(p, seed), shaky(q, seed + 50)), p * q)


def test_a_product_does_not_ask_for_too_much():
    for p, q in ((3, 5), (1000, 2), (2, 10**9)):
        asked = []
        x = times(shaky(Fraction(p), asked=asked), shaky(Fraction(q), asked=asked))
        x(100)
        assert max(asked) <= 100 + log2(p + q) + 5


def test_long_chains_keep_the_promise():
    x = rational(1)
    for i in range(1, 9):
        x = add(times(x, rational(Fraction(1, 2))), shaky(Fraction(i, 3), i))
    want = Fraction(1)
    for i in range(1, 9):
        want = want / 2 + Fraction(i, 3)
    assert keeps(x, want, range(0, 60, 7))


def test_a_root_times_itself():
    for q in (2, Fraction(5, 3), 1234567):
        assert keeps(times(root(q), root(q)), Fraction(q), range(0, 200, 9))


def test_which_of_two_numbers_is_smaller():
    tiny = HALF**200
    p = Fraction(1, 3)
    for seed in range(10):
        x, y = shaky(p, seed), shaky(p + tiny, seed + 50)
        assert less(x, y) is True and less(y, x) is False
    assert less(rational(-1), rational(1)) and not less(rational(7), rational(-7))


def test_two_sums_that_look_equal():
    def total(numbers):
        s = rational(0)
        for k in numbers:
            s = add(s, root(1_000_000 + k))
        return s

    a = total([1, 25, 31, 84, 87, 134, 158, 182, 198])
    b = total([2, 18, 42, 66, 113, 116, 169, 175, 199])
    assert less(a, b) and not less(b, a)
    # The difference is 3.3134865... * 10**-37.
    gap = (b(200) - a(200)) * 10**44
    assert round(gap) == 33134866
