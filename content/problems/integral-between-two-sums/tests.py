import math
import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
bounds, slices, bounds_with_turns = mod.bounds, mod.slices, mod.bounds_with_turns

F = Fraction


def test_two_slices_under_one_over_x():
    # Lower: 1/2 * (2/3 + 1/2). Upper: 1/2 * (1 + 2/3).
    assert tuple(bounds(lambda x: 1 / F(x), 1, 2, 2)) == (F(7, 12), F(5, 6))


def test_the_sums_for_a_square_have_a_formula():
    # 1 + 4 + 9 + ... + n**2 = n * (n + 1) * (2 * n + 1) / 6
    for n in range(1, 30):
        low, high = bounds(lambda x: x * x, 0, 1, n)
        assert low == F((n - 1) * (2 * n - 1), 6 * n * n)
        assert high == F((n + 1) * (2 * n + 1), 6 * n * n)


def test_falling_functions_and_negative_values():
    low, high = bounds(lambda x: -x, 0, 2, 4)
    assert (low, high) == (F(-5, 2), F(-3, 2))
    low, high = bounds(lambda x: x**3 - 5, -2, 1, 7)
    assert low < F(-15, 4) - 15 < high


def test_a_constant_has_no_gap():
    assert tuple(bounds(lambda x: 7, 2, 5, 3)) == (21, 21)
    assert slices(lambda x: 7, 2, 5, F(1, 10**9)) == 1


def test_the_area_lies_between_for_powers():
    rng = random.Random(0)
    for _ in range(60):
        k, a = rng.randint(0, 6), F(rng.randint(0, 9), 3)
        b, n = a + F(rng.randint(1, 9), 4), rng.randint(1, 25)
        low, high = bounds(lambda x: x**k, a, b, n)
        assert low <= F(b ** (k + 1) - a ** (k + 1), k + 1) <= high
        assert high - low == (b - a) * (b**k - a**k) / n


def test_a_function_with_a_jump():
    def step(x):
        return 0 if x < F(1, 3) else 1
    low, high = bounds(step, 0, 1, 100)
    assert low <= F(2, 3) <= high and high - low == F(1, 100)


def test_the_number_of_slices_is_the_smallest_one():
    f = lambda x: 1 / F(x)
    for gap in (F(1, 2), F(1, 10), F(3, 100), 5):
        n = slices(f, 1, 3, gap)
        low, high = bounds(f, 1, 3, n)
        assert type(n) is int and high - low <= gap
        if n > 1:
            low, high = bounds(f, 1, 3, n - 1)
            assert high - low > gap
    assert slices(f, 1, 2, F(1, 10**12)) == 5 * 10**11


def test_the_slices_are_found_with_two_calls():
    calls = []

    def f(x):
        calls.append(x)
        return x * x
    slices(f, 0, 3, F(1, 10**6))
    assert len(calls) <= 2


def test_functions_that_rise_and_fall():
    low, high = bounds_with_turns(lambda x: x * (1 - x), [0, F(1, 2), 1], 50)
    assert low < F(1, 6) < high and high - low == F(1, 200)
    # The area under 4 / (1 + x**2) from -1 to 1 is 2 * pi. It turns at 0.
    low, high = bounds_with_turns(lambda x: 4 / F(1 + x * x), [-1, 0, 1], 200)
    assert low < 2 * math.pi < high and high - low == F(1, 50)
    f = lambda x: x**3 - 3 * x
    low, high = bounds_with_turns(f, [-2, -1, 1, 3], 40)
    assert low < F(81 - 16, 4) - F(3 * (9 - 4), 2) < high
