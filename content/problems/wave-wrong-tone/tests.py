import math
import random
from fractions import Fraction

import numpy as np
from _load import load_solution

mod = load_solution(__file__)
heard, seen, between = mod.heard, mod.seen, mod.between


def test_low_tones_stay_as_they_are():
    for f in (0, 1, 440, 22050, Fraction(1, 3)):
        assert heard(f, 44100) == f
    assert heard(44100, 44100) == 0 and heard(44101, 44100) == 1


def test_high_tones_give_the_same_measurements():
    rng = random.Random(0)
    n = np.arange(60)
    for _ in range(100):
        rate = Fraction(rng.randint(1, 60), rng.randint(1, 5))
        f = Fraction(rng.randint(0, 900), rng.randint(1, 9))
        low = heard(f, rate)
        assert 0 <= 2 * low <= rate
        waves = [np.cos(2 * np.pi * float(x / rate) * n) for x in (f, Fraction(low))]
        assert np.allclose(*waves, atol=1e-8)


def test_wheels_by_looking_at_the_pictures():
    # The angle of the nearest spoke moves by the smallest step that fits.
    rng = random.Random(1)
    for _ in range(200):
        turns = Fraction(rng.randint(-400, 400), rng.randint(1, 20))
        spokes, pictures = rng.randint(1, 16), rng.randint(8, 60)
        v = seen(turns, spokes, pictures)
        step, way = v / pictures, turns / pictures
        assert ((step - way) * spokes).denominator == 1
        assert -1 < 2 * step * spokes <= 1


def test_forward_backward_and_standing_still():
    assert seen(2, 12, 24) == 0 and seen(Fraction(21, 10), 12, 24) == Fraction(1, 10)
    assert seen(Fraction(19, 10), 12, 24) == Fraction(-1, 10)
    assert seen(1, 12, 24) == 1 and seen(-1, 12, 24) == 1
    assert seen(Fraction(-1, 2), 1, 24) == Fraction(-1, 2)


def some_signal(rng, n):
    waves = [(k, rng.uniform(-1, 1), rng.uniform(-1, 1)) for k in range(n // 2 + 1)]

    def signal(t):
        return sum(
            a * math.cos(2 * math.pi * k * t / n)
            + b * math.sin(2 * math.pi * k * t / n)
            for k, a, b in waves
        )

    return signal


def test_the_measurements_know_what_is_between():
    rng = random.Random(2)
    for n in (1, 3, 5, 21, 101):
        signal = some_signal(rng, n)
        samples = [signal(k) for k in range(n)]
        for _ in range(5):
            t = rng.uniform(-n, 2 * n)
            assert abs(between(samples, t) - signal(t)) < 1e-9


def test_the_measurements_themselves_are_kept():
    rng = random.Random(3)
    samples = [rng.uniform(-10, 10) for _ in range(9)]
    assert all(abs(between(samples, n) - x) < 1e-9 for n, x in enumerate(samples))
    assert all(abs(between(samples, n - 9) - x) < 1e-9 for n, x in enumerate(samples))
