import math
import random
import time

from _load import load_solution

mod = load_solution(__file__)
wheel, every, subsets = mod.wheel, mod.every, mod.subsets


def polynomial(coefficients, calls=None):
    def f(x):
        if calls is not None:
            calls.append(x)
        total = 0
        for c in reversed(coefficients):
            total = total * x + c
        return total

    return f


def count(n, m):
    """How many subsets have each remainder, one number after the other."""
    ways = [1] + [0] * (m - 1)
    for k in range(1, n + 1):
        ways = [ways[r] + ways[(r - k) % m] for r in range(m)]
    return ways[0]


def test_the_wheel_with_four_seats():
    assert all(
        abs(z - w) < 1e-12 for z, w in zip(wheel(4), [1, 1j, -1, -1j], strict=True)
    )


def test_the_seats_are_powers_of_the_second_one():
    for m in range(1, 61):
        seats = wheel(m)
        assert len(seats) == m and abs(seats[0] - 1) < 1e-12
        assert all(abs(z**m - 1) < 1e-10 for z in seats)
        for k, z in enumerate(seats):
            assert math.isclose(z.real, math.cos(math.tau * k / m), abs_tol=1e-12)
            assert math.isclose(z.imag, math.sin(math.tau * k / m), abs_tol=1e-12)


def test_every_third_number_in_a_row_of_pascal():
    for n in range(20):
        for r in range(3):
            want = sum(math.comb(n, k) for k in range(r, n + 1, 3))
            assert abs(every(lambda x: (1 + x) ** n, 3, r) - want) < 1e-6


def test_every_remainder_of_random_polynomials():
    rng = random.Random(0)
    for _ in range(100):
        c = [
            complex(rng.randint(-9, 9), rng.randint(-9, 9))
            for _ in range(rng.randint(1, 40))
        ]
        m = rng.randint(1, 12)
        for r in range(m):
            assert abs(every(polynomial(c), m, r) - sum(c[r::m])) < 1e-9


def test_a_large_wheel_finds_single_coefficients():
    c = [3, 1, 4, 1, 5, 9, 2, 6]
    assert all(abs(every(polynomial(c), 8, r) - c[r]) < 1e-9 for r in range(8))
    assert abs(every(polynomial(c), 60, 30)) < 1e-9


def test_the_polynomial_is_called_once_for_each_seat():
    calls = []
    every(polynomial(list(range(1000)), calls), 7, 3)
    assert len(calls) <= 7


def test_small_sets_by_going_through_all_subsets():
    for n in range(11):
        for m in (1, 2, 3, 5, 7, 60):
            sums = [sum(k + 1 for k in range(n) if s >> k & 1) for s in range(2**n)]
            assert subsets(n, m) == sum(x % m == 0 for x in sums), (n, m)


def test_large_sets_without_going_through_them():
    start = time.thread_time()
    for n in (25, 33, 40):
        for m in (2, 3, 5, 12, 40, 60):
            assert subsets(n, m) == count(n, m), (n, m)
            assert type(subsets(n, m)) is int
    assert time.thread_time() - start < 1
