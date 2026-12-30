import time
from itertools import combinations
from math import isqrt

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
smooth, even_subsets, factor = mod.smooth, mod.even_subsets, mod.factor


def primes_up_to(bound):
    return [p for p in range(2, bound + 1) if all(p % q for q in range(2, p))]


def is_product(value, primes):
    for p in primes:
        while value % p == 0:
            value //= p
    return value == 1


def test_smooth_numbers_of_a_small_n():
    assert smooth(1649, [2, 5], 41, 20) == [41, 43, 57]
    assert smooth(1649, [2, 5], 42, 15) == [43]
    assert smooth(1649, [2, 5], 44, 5) == []


def test_smooth_agrees_with_dividing_each_number():
    primes = primes_up_to(30)
    for n in (91, 1649, 10403, 999_919, 10**9 + 1):
        for start, length in ((isqrt(n) + 1, 400), (isqrt(n) + 57, 1), (2 * n, 90)):
            xs = range(start, start + length)
            right = [x for x in xs if is_product(x * x - n, primes)]
            assert smooth(n, primes, start, length) == right


def test_high_powers_of_a_prime_are_found():
    for p, power in ((2, 2**41), (3, 3**26), (7, 7**14)):
        n = (2**21 + 1) ** 2 - power
        assert smooth(n, [p], 2**21 - 100, 200) == [2**21 + 1]


def test_smooth_does_not_divide_each_number_by_each_prime():
    n = 54744717694541744161
    primes = primes_up_to(2000)
    start = time.thread_time()
    xs = smooth(n, primes, isqrt(n) + 1, 150_000)
    assert time.thread_time() - start < 4
    assert len(xs) > 50 and xs == sorted(set(xs))
    assert all(is_product(x * x - n, primes) for x in xs)


def test_even_subsets_by_hand():
    got = even_subsets([[5, 0], [3, 2], [6, 2]])
    assert sorted(sorted(s) for s in got) == [[0, 1], [2]]
    assert even_subsets([[1, 0, 0], [0, 1, 0], [1, 1, 1]]) == []
    assert even_subsets([]) == []


def test_there_is_one_subset_for_each_row_that_is_not_needed():
    rng = np.random.default_rng(0)
    for m, n in ((1, 3), (6, 4), (9, 9), (12, 5), (5, 12)):
        for _ in range(10):
            rows = rng.integers(0, 4, (m, n)).tolist()
            subsets = even_subsets(rows)
            sums = {(0,) * n}
            for row in rows:
                sums |= {tuple((a + b) % 2 for a, b in zip(s, row)) for s in sums}
            assert len(subsets) == m - len(sums).bit_length() + 1
            assert len({max(s) for s in subsets}) == len(subsets)
            for s in subsets:
                assert len(set(s)) == len(s) > 0
                assert all(sum(rows[i][j] for i in s) % 2 == 0 for j in range(n))


def test_small_products_of_two_primes():
    assert factor(1649, 5) == (17, 97)
    for p, q in combinations((101, 103, 211, 1009), 2):
        assert factor(p * q, 100) == (p, q)


def test_twenty_digits_are_factored():
    start = time.thread_time()
    p, q = factor(54744717694541744161, 500)
    assert time.thread_time() - start < 15
    assert p * q == 54744717694541744161 and 1 < p < q
