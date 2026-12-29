import math
import random
import time
from decimal import Decimal, localcontext
from fractions import Fraction

from _load import load_solution

mod = load_solution(__file__)
orbit, forecast, bits_lost = mod.orbit, mod.forecast, mod.bits_lost

F = Fraction


def with_decimals(x, steps):
    """The same rule in decimal arithmetic with very many digits."""
    with localcontext() as context:
        context.prec = 40 + steps
        y = Decimal(x.numerator) / Decimal(x.denominator)
        for _ in range(steps):
            y = 4 * y * (1 - y)
        return float(y)


def test_the_first_steps_by_hand():
    assert orbit(0.25, 0) == 0.25 and orbit(0.25, 1) == 0.75 and orbit(0.5, 1) == 1
    assert forecast(F(1, 4), 0) == 0.25 and forecast(F(1, 4), 1) == 0.75


def test_starts_that_stay_or_die():
    for n in (1, 5, 200, 2000):
        assert abs(forecast(F(3, 4), n) - 0.75) < 1e-12
    assert forecast(F(1, 2), 2) == 0 and forecast(F(1, 2), 300) == 0


def test_the_forecast_for_few_steps_is_exact():
    rng = random.Random(0)
    for _ in range(30):
        x = start = F(rng.randint(1, 99), 100)
        for n in range(9):
            assert abs(forecast(start, n) - float(x)) < 1e-12
            x = 4 * x * (1 - x)


def test_the_forecast_for_many_steps():
    rng = random.Random(1)
    for n in (50, 100, 333, 1000):
        x = F(rng.randint(1, 999), 1000)
        assert abs(forecast(x, n) - with_decimals(x, n)) < 1e-12, (x, n)


def test_two_thousand_steps_in_time():
    start = time.thread_time()
    value = forecast(F(3, 10), 2000)
    assert time.thread_time() - start < 1
    assert abs(value - with_decimals(F(3, 10), 2000)) < 1e-12


def test_floats_are_right_first_and_wrong_later():
    x = F(3, 10)
    assert abs(orbit(0.3, 20) - with_decimals(x, 20)) < 1e-9
    assert any(abs(orbit(0.3, n) - with_decimals(x, n)) > 0.1 for n in range(50, 70))


def test_one_bit_is_lost_in_each_step():
    for x in (0.3, 0.1234, 0.77):
        assert abs(bits_lost(4, x, 50_000) - 1) < 0.02


def test_errors_die_out_in_a_cycle():
    # For r = 2.5 every orbit ends at 0.6, where the slope is -1/2: one bit is won.
    assert abs(bits_lost(2.5, 0.3, 20_000) + 1) < 1e-3
    # For r = 3.2 it ends in a cycle of two values. Their slopes have the
    # product 4 + 2 * r - r * r.
    want = math.log2(abs(4 + 2 * 3.2 - 3.2**2)) / 2
    assert abs(bits_lost(3.2, 0.3, 20_000) - want) < 0.01


def test_the_mean_of_a_few_steps_by_hand():
    # The values are 1/4 and 3/4, with the slopes 2 and -2.
    assert math.isclose(bits_lost(4, 0.25, 2), 1)
    assert math.isclose(bits_lost(2, 0.25, 1), 0, abs_tol=1e-12)
