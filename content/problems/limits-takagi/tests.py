import random
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
takagi, slope, tolerance = mod.takagi, mod.slope, mod.tolerance

F = Fraction


def first_terms(x, n):
    """The sum of the first n terms, with x as a fraction."""
    total = F(0)
    for k in range(n):
        y = 2**k * F(x)
        total += abs(y - round(y)) / 2**k
    return total


def test_values_at_simple_places():
    assert takagi(0) == 0 and takagi(5) == 0
    assert takagi(F(1, 2)) == F(1, 2) and takagi(F(1, 4)) == F(1, 2)
    assert takagi(F(1, 3)) == F(2, 3)


def test_the_sum_is_exact_and_not_cut_off():
    rng = random.Random(0)
    for _ in range(100):
        x = F(rng.randint(-300, 300), rng.randint(1, 60))
        value = takagi(x)
        assert isinstance(value, (int, Fraction))
        assert 0 <= value - first_terms(x, 80) <= F(1, 2**80), x


def test_the_function_repeats_itself_in_small():
    # T(x) = s(x) + T(2x) / 2 holds for every x.
    rng = random.Random(1)
    for _ in range(50):
        x = F(rng.randint(0, 2000), rng.randint(1, 2000))
        assert takagi(x) == abs(x - round(x)) + takagi(2 * x) / 2
        assert takagi(x) == takagi(1 - x) == takagi(x - 7)


def test_the_slopes_come_from_the_binary_digits():
    rng = random.Random(2)
    for _ in range(60):
        x, n = F(rng.randint(-99, 99), rng.randint(1, 40)), rng.randint(0, 30)
        digits = [(2**k * x) % 1 >= F(1, 2) for k in range(n)]
        assert slope(x, n) == sum(-1 if one else 1 for one in digits), (x, n)


def test_the_slopes_never_settle_down():
    for x in (F(1, 3), F(1, 7), F(3, 8), F(17, 100), 0):
        slopes = [slope(x, n) for n in range(40)]
        assert all(abs(b - a) == 1 for a, b in zip(slopes, slopes[1:]))


def test_the_promise_about_close_places_is_kept():
    rng = random.Random(3)
    for epsilon in (5, 1, F(1, 3), F(1, 10), F(1, 1000)):
        d = tolerance(epsilon)
        assert d > 0 and isinstance(d, (int, Fraction))
        for _ in range(100):
            x = F(rng.randint(0, 2**12), 2**12)
            y = x + d * F(rng.randint(-8, 8), 8)
            assert abs(first_terms(x, 40) - first_terms(y, 40)) <= epsilon + F(1, 2**39)


def test_the_answer_is_not_far_too_small():
    for epsilon in (1, F(1, 10), F(1, 10**4), F(1, 10**9)):
        assert tolerance(epsilon) >= F(epsilon) ** 2 / 100
