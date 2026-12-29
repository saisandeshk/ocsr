import random
import sys
import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
transform, convolve_mod = mod.transform, mod.convolve_mod
convolve, multiply, PRIMES = mod.convolve, mod.multiply, mod.PRIMES


def slowly(a, b):
    result = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            result[i + j] += x * y
    return result


def root(n, p):
    return pow(3, (p - 1) // n, p)


def test_transform_follows_the_formula_for_small_primes():
    for a, w, p in (
        ([5], 1, 17),
        ([3, 16], 16, 17),
        ([1, 2, 3, 4], 4, 17),
        ([0, 1, 0, 0], 13, 17),
    ):
        n = len(a)
        right = [
            sum(x * pow(w, j * k, p) for j, x in enumerate(a)) % p for k in range(n)
        ]
        assert transform(np.array(a), w, p).tolist() == right


def test_transform_does_not_overflow_with_the_large_primes():
    for p in PRIMES:
        w, a = root(32, p), np.full(32, p - 1)
        a[::3] = p // 2
        right = [
            sum(int(x) * pow(w, j * k, p) for j, x in enumerate(a)) % p
            for k in range(32)
        ]
        assert transform(a, w, p).tolist() == right
        assert a[1] == p - 1 and a[3] == p // 2


def test_the_inverse_gives_the_numbers_back():
    p = PRIMES[0]
    a = np.random.default_rng(1).integers(0, p, 1024)
    back = transform(transform(a, root(1024, p), p), pow(root(1024, p), -1, p), p)
    assert (back * pow(1024, -1, p) % p == a).all()


def test_convolve_mod_for_different_lengths():
    rng = random.Random(2)
    for p in PRIMES:
        for m, n in ((1, 1), (1, 5), (4, 5), (3, 6), (8, 1), (20, 13)):
            a, b = ([rng.randrange(p) for _ in range(k)] for k in (m, n))
            c = convolve_mod(np.array(a), np.array(b), p)
            assert c.tolist() == [v % p for v in slowly(a, b)]


def test_convolve_is_exact_for_large_and_negative_numbers():
    rng = random.Random(3)
    for size in (1, 10**5, 10**12):
        a, b = ([rng.randint(-size, size) for _ in range(k)] for k in (12, 7))
        c = convolve(a, b)
        assert c == slowly(a, b)
        assert all(type(v) is int for v in c)
    assert convolve([-1], [10**25]) == [-(10**25)]
    assert convolve([10**20, -(10**20)], [38 * 10**4]) == [38 * 10**24, -38 * 10**24]


def test_short_numbers_are_multiplied_right():
    for x, y in (
        (0, 0),
        (0, 123456789),
        (7, 8),
        (9999, 10001),
        (10**12, 10**5),
        (123, 45678901),
    ):
        assert multiply(str(x), str(y)) == str(x * y)


def test_numbers_of_all_lengths_agree_with_python():
    rng = random.Random(4)
    for digits in range(1, 60):
        x, y = rng.randrange(10**digits), rng.randrange(10 ** (60 - digits))
        assert multiply(str(x), str(y)) == str(x * y)


def test_a_hundred_thousand_digits_are_all_right():
    rng = random.Random(5)
    x = "9" * 50_000 + "".join(rng.choices("0123456789", k=50_000))
    y = "9" * 60_000
    begin = time.thread_time()
    product = multiply(x, y)
    assert time.thread_time() - begin < 5
    limit = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(0)
    try:
        same = product == str(int(x) * 10**60_000 - int(x))
    finally:
        sys.set_int_max_str_digits(limit)
    assert same
