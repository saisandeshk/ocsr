import math
import time

from _load import load_solution

mod = load_solution(__file__)
period, measured_period = mod.period, mod.measured_period
seconds_lost = mod.seconds_lost


def close(x, y, rel=1e-12):
    return math.isclose(x, y, rel_tol=rel)


def tiny(length):
    return math.tau * math.sqrt(length / 9.81)


def by_the_series(length, angle):
    """The period from the integral, with the root written as an endless sum."""
    k2, total, term = math.sin(angle / 2) ** 2, 0.0, 1.0
    n = 0
    while term > 1e-18:
        total += term
        n += 1
        term *= ((2 * n - 1) / (2 * n)) ** 2 * k2
    return tiny(length) * total


def by_an_area(length, angle, n=400):
    """The area under 1 / sqrt(1 - (k * sin(phi))**2), with equal slices."""
    k = math.sin(angle / 2)
    values = [1 / math.sqrt(1 - (k * math.sin(math.pi / 2 * (i + 0.5) / n)) ** 2)
              for i in range(n)]
    return 4 * math.sqrt(length / 9.81) * math.pi / 2 * sum(values) / n


def test_tiny_swings_have_the_known_period():
    assert close(period(1, 1e-7), tiny(1)) and close(period(0.25, 1e-7), tiny(1) / 2)


def test_the_period_agrees_with_an_endless_sum():
    for length in (0.3, 1, 67):
        for angle in (0.01, 0.5, 1.0, math.pi / 2, 2.5):
            assert close(period(length, angle), by_the_series(length, angle))


def test_the_period_agrees_with_an_area():
    for angle in (0.1, 1.5, 2.9, 3.1):
        assert close(period(2, angle), by_an_area(2, angle), rel=1e-11)


def test_the_period_grows_with_the_angle():
    values = [period(1, k / 100) for k in range(1, 314)]
    assert all(a < b for a, b in zip(values, values[1:]))
    assert values[-1] > 4 * values[0]


def test_the_swinging_pendulum_agrees_with_the_formula():
    for length, angle in [(1, 0.1), (1, 1.5), (0.5, 2.5), (20, 0.8), (1, 3.1)]:
        want = by_an_area(length, angle)
        assert close(measured_period(length, angle), want, rel=1e-6), (length, angle)


def test_the_measurement_takes_little_time():
    start = time.thread_time()
    measured_period(1, 3.1)
    assert time.thread_time() - start < 0.5


def test_a_clock_with_ten_degrees():
    angle = math.radians(10)
    slow = by_the_series(1, angle) / tiny(1)
    # In one day it makes 86400 / slow of the seconds that it should count.
    assert close(seconds_lost(angle), 86400 - 86400 / slow, rel=1e-9)
    assert 164 < seconds_lost(angle) < 165


def test_twice_the_angle_loses_four_times_as_much():
    ratio = seconds_lost(0.02) / seconds_lost(0.01)
    assert abs(ratio - 4) < 1e-3
