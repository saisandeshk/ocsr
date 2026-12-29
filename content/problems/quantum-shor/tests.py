import cmath
import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
distribution, guess_period, factor = mod.distribution, mod.guess_period, mod.factor


def by_loops(a, N, t):
    """The formula, term by term."""
    Q = 2**t
    result = []
    for y in range(Q):
        sums = {}
        for x in range(Q):
            v = a**x % N
            sums[v] = sums.get(v, 0) + cmath.exp(2j * math.pi * x * y / Q) / Q
        result.append(sum(abs(s) ** 2 for s in sums.values()))
    return result


def period(a, N):
    r, value = 1, a
    while value != 1:
        r, value = r + 1, value * a % N
    return r


class Repeating:
    """A generator that measures given numbers, one after the other."""

    def __init__(self, *numbers):
        self.numbers = list(numbers)

    def choice(self, n, *args, p=None, **kwargs):
        assert n == len(p) and np.isclose(np.sum(p), 1)
        return np.int64(self.numbers.pop(0))


def test_a_period_that_divides_the_length_has_sharp_peaks():
    # 7, 4, 13, 1: the period is 4.
    P = distribution(7, 15, 8)
    want = np.zeros(256)
    want[[0, 64, 128, 192]] = 0.25
    assert P.shape == (256,) and np.allclose(P, want)


def test_the_probabilities_follow_the_formula():
    for a, N, t in ((2, 21, 5), (5, 14, 6), (3, 10, 4)):
        assert np.allclose(distribution(a, N, t), by_loops(a, N, t))


def test_the_probabilities_add_up_to_one():
    assert np.isclose(distribution(2, 35, 11).sum(), 1)


def test_the_peaks_stand_at_the_multiples_of_q_over_r():
    P = distribution(2, 21, 9)  # the period is 6
    want = [round(512 * s / 6) for s in range(6)]
    assert sorted(np.argsort(P)[-6:]) == want
    assert all(P[y] > 0.405 / 6 for y in want)


def test_the_closest_fraction_by_hand():
    assert guess_period(85, 9, 21) == 6  # 0.16602 is close to 1/6
    assert guess_period(171, 9, 21) == 3
    assert guess_period(256, 9, 21) == 2
    assert guess_period(0, 9, 21) == 1
    assert type(guess_period(427, 9, 21)) is int


def test_the_denominator_stays_below_n():
    # 5/32 itself has the denominator 32. Below 20, the closest one is 3/19.
    fractions = {(p, q) for q in range(1, 20) for p in range(q + 1)}
    p, q = min(fractions, key=lambda f: (abs(5 / 32 - f[0] / f[1]), f[1]))
    assert (p, q) == (3, 19) and guess_period(5, 5, 20) == 19
    assert guess_period(5, 5, 19) == 13  # 2/13


def test_each_good_measurement_gives_the_period():
    for a, N in ((2, 21), (3, 35), (2, 77)):
        t, r = (N * N - 1).bit_length(), period(a, N)
        for s in range(r):
            y = round(2**t * s / r)
            assert guess_period(y, t, N) == r // math.gcd(s, r)


def test_products_of_two_primes_are_split():
    rng = np.random.default_rng(1)
    got = [factor(N, a, rng) for N, a in ((15, 7), (21, 2), (35, 3), (91, 2))]
    assert got == [(3, 5), (3, 7), (5, 7), (7, 13)]


def test_an_odd_period_leads_to_nothing():
    assert period(4, 21) == 3
    assert factor(21, 4, np.random.default_rng(2)) is None


def test_a_root_of_minus_one_leads_to_nothing():
    # 14 is -1 modulo 15, and 2**6 is -1 modulo 65.
    assert factor(15, 14, np.random.default_rng(3)) is None
    assert factor(65, 2, np.random.default_rng(3)) is None


def test_bad_measurements_are_thrown_away():
    # 0 gives 1, 171 gives 3 and 256 gives 2. Only 85 gives the period 6.
    rng = Repeating(0, 171, 256, 85, 0, 0)
    assert factor(21, 2, rng) == (3, 7) and rng.numbers == [0, 0]


def test_a_multiple_of_the_period_does_no_harm():
    # 43 / 512 is close to 1/12: twice the period of 2 modulo 21.
    assert guess_period(43, 9, 21) == 12
    assert factor(21, 2, Repeating(43)) == (3, 7)


def test_every_base_agrees_with_the_period():
    rng = np.random.default_rng(4)
    for a in range(2, 33):
        if math.gcd(a, 33) == 1:
            r = period(a, 33)
            good = r % 2 == 0 and pow(a, r // 2, 33) != 32
            assert factor(33, a, rng) == ((3, 11) if good else None)
