import math
import random

from _load import load_solution

mod = load_solution(__file__)
combine, leftover, helps_below = mod.combine, mod.leftover, mod.helps_below


def value(waves, x):
    return sum(a * math.sin(x + start) for a, start in waves)


def loudest(f, d, n=20_000):
    """The highest value of the sum, looked for at many moments of one period."""
    w = 2 * math.pi * f
    return max(
        math.sin(w * t) - math.sin(w * (t - d)) for t in (i / (n * f) for i in range(n))
    )


def test_a_wave_alone_stays_as_it_is():
    height, start = combine([(2.5, 1.2)])
    assert math.isclose(height, 2.5) and math.isclose(start, 1.2)


def test_a_wave_with_a_negative_height():
    height, start = combine([(-2, 0.5)])
    assert math.isclose(height, 2) and math.isclose(start, 0.5 - math.pi)


def test_the_sum_is_right_at_every_moment():
    rng = random.Random(0)
    for _ in range(100):
        waves = [
            (rng.uniform(-3, 3), rng.uniform(-7, 7)) for _ in range(rng.randint(1, 6))
        ]
        height, start = combine(waves)
        assert height >= 0 and -math.pi <= start <= math.pi
        for x in (0, 0.3, 1.9, 4.4, 5.9):
            assert abs(height * math.sin(x + start) - value(waves, x)) < 1e-9


def test_waves_that_cancel_each_other():
    third = 2 * math.pi / 3
    assert combine([(1, 0), (1, third), (1, 2 * third)])[0] < 1e-9
    assert combine([(1, 0.7), (-1, 0.7)])[0] < 1e-9
    assert combine([])[0] == 0


def test_the_leftover_is_the_loudest_moment_of_the_sum():
    for f, d in [(100, 50e-6), (3000, 50e-6), (440, 1e-3), (7000, 2e-4)]:
        assert abs(leftover(f, d) - loudest(f, d)) < 1e-6


def test_a_delay_of_a_whole_period_does_no_harm():
    assert leftover(1000, 1e-3) < 1e-9 and leftover(500, 4e-3) < 1e-9


def test_a_delay_of_half_a_period_makes_it_twice_as_loud():
    assert abs(leftover(1000, 0.5e-3) - 2) < 1e-9
    assert abs(leftover(1000, 1.5e-3) - 2) < 1e-9


def test_the_limit_is_where_nothing_is_gained():
    for d in (50e-6, 1e-3, 0.25):
        f = helps_below(d)
        assert abs(leftover(f, d) - 1) < 1e-9
        for part in range(1, 100):
            assert leftover(f * part / 100, d) < 1
        assert loudest(1.05 * f, d) > 1 > loudest(0.95 * f, d)
