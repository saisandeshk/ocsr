import random
import time
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
compose, repeat, payment = mod.compose, mod.repeat, mod.payment

F = Fraction


def call(f, x):
    return f[0] * x + f[1]


def test_the_order_of_two_functions_matters():
    double, add = (2, 0), (1, 3)
    assert tuple(compose(add, double)) == (2, 3)
    assert tuple(compose(double, add)) == (2, 6)


def test_composing_is_calling_one_after_the_other():
    rng = random.Random(0)
    for _ in range(200):
        f, g = [
            (F(rng.randint(-9, 9), rng.randint(1, 9)), rng.randint(-9, 9)) for _ in "fg"
        ]
        h = compose(f, g)
        for x in (0, 1, F(-7, 3)):
            assert call(h, x) == call(f, call(g, x))


def test_repeating_is_calling_many_times():
    rng = random.Random(1)
    for n in range(40):
        f = (F(rng.randint(-5, 5), rng.randint(1, 4)), F(rng.randint(-9, 9), 2))
        x = want = F(3, 7)
        for _ in range(n):
            want = call(f, want)
        assert call(repeat(f, n), x) == want, n


def test_no_repetition_changes_nothing():
    assert tuple(repeat((5, 7), 0)) == (1, 0) and tuple(repeat((5, 7), 1)) == (5, 7)


def test_very_many_repetitions():
    start = time.thread_time()
    assert tuple(repeat((1, 3), 10**15)) == (1, 3 * 10**15)
    assert tuple(repeat((-1, 4), 10**15 + 1)) == (-1, 4)
    assert tuple(repeat((-1, 4), 10**15)) == (1, 0)
    assert tuple(repeat((0, 5), 10**15)) == (0, 5)
    assert time.thread_time() - start < 0.5


def test_the_debt_is_exactly_zero_in_the_end():
    for debt, rate, months in [
        (200_000, F(4, 1200), 360),
        (1000, F(1, 100), 12),
        (F(999, 7), F(3, 50), 5),
        (50, 1, 3),
    ]:
        m, x = payment(debt, rate, months), debt
        assert isinstance(m, (int, Fraction))
        for k in range(months):
            assert x > 0, k
            x = x + x * rate - m
        assert x == 0


def test_a_loan_without_interest():
    assert payment(1200, 0, 12) == 100 and payment(100, 0, 7) == F(100, 7)


def test_a_single_month_costs_the_interest_once():
    assert payment(1000, F(1, 20), 1) == 1050
