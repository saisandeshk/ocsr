import math
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
Detector = mod.Detector


def fed(times, **options):
    detector = Detector(**options)
    for t in times:
        detector.beat(t)
    return detector


def test_nothing_is_known_at_the_beginning():
    detector = Detector()
    assert detector.phi(100) == 0 and detector.patience(3) == math.inf
    detector.beat(5)
    assert detector.phi(1000) == 0 and detector.patience(3) == math.inf


def test_a_silence_of_the_mean_length_is_one_in_two():
    detector = fed([0, 1, 3, 4, 6])
    # The gaps are 1, 2, 1, 2 with the mean 1.5.
    assert detector.phi(7.5) == pytest.approx(math.log10(2))


def test_the_well_known_shares_of_a_normal_distribution():
    detector = fed([0, 1, 3, 4, 6])
    # One, two and three times the standard deviation of 0.5 above the mean.
    for z, share in ((1, 0.158655), (2, 0.0227501), (3, 0.00134990)):
        assert detector.phi(6 + 1.5 + z / 2) == pytest.approx(
            -math.log10(share), abs=1e-5
        )


def test_a_perfectly_regular_server_gets_some_room():
    detector = fed(range(50), least=0.1)
    assert detector.phi(49 + 1.2) == pytest.approx(-math.log10(0.0227501), abs=1e-5)
    assert detector.phi(49 + 1.2) > fed(range(50), least=0.3).phi(49 + 1.2)


def test_only_the_last_gaps_count():
    times = [0, 50, 100, 101, 103, 104, 106]
    assert fed(times, size=4).phi(108) == pytest.approx(fed([0, 1, 3, 4, 6]).phi(8))
    assert fed(times, size=100).phi(108) < 0.5


def test_a_very_long_silence():
    detector = fed([0, 1, 2, 3])
    assert detector.phi(3 + 1 + 0.05 * 30) == pytest.approx(197.3, abs=0.1)
    assert detector.phi(1000) == math.inf


def test_the_patience_leads_to_the_level():
    rng = random.Random(1)
    for _ in range(50):
        times, t = [], 0
        for _ in range(rng.randint(2, 40)):
            t += rng.uniform(0.5, 3)
            times.append(t)
        detector = fed(times)
        for level in (0.1, 1, 3, 8, 12):
            wait = detector.patience(level)
            assert detector.phi(t + wait) == pytest.approx(level, abs=1e-4)


def test_the_patience_can_be_checked_by_halving():
    detector = fed([0, 1, 3, 4, 6])
    low, high = 0.0, 50.0
    for _ in range(100):
        middle = (low + high) / 2
        low, high = (middle, high) if detector.phi(6 + middle) < 12 else (low, middle)
    assert detector.patience(12) == pytest.approx(low, abs=1e-6)


def test_the_share_of_false_alarms_is_the_promised_one():
    rng = random.Random(3)
    t, times = 0.0, []
    for _ in range(20_000):
        t += rng.gauss(10, 1)
        times.append(t)
    detector = fed(times[:5000], size=5000)
    wait = detector.patience(2)
    late = sum(b - a > wait for a, b in zip(times[5000:], times[5001:]))
    assert late / 15_000 == pytest.approx(0.01, abs=0.004)
