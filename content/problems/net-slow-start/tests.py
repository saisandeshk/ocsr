import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
in_flight, load_time = mod.in_flight, mod.load_time


def test_the_line_holds_bandwidth_times_time():
    assert in_flight(0.05, 2_000_000) == pytest.approx(100_000)


def test_one_round_is_enough_for_a_small_file():
    assert load_time(500, 0.1, 1e9, first=1000) == pytest.approx(0.1 + 500 / 1e9)
    assert load_time(1000, 0.1, 1e9, first=1000) == pytest.approx(0.1 + 1000 / 1e9)
    assert load_time(1000, 0.1, 1e9, first=1000, trips=3) == pytest.approx(
        0.4 + 1000 / 1e9
    )


def test_each_round_sends_twice_as_much():
    for size, rounds, rest in [
        (1001, 2, 1),
        (3000, 2, 2000),
        (3001, 3, 1),
        (7000, 3, 4000),
        (7001, 4, 1),
    ]:
        want = rounds * 0.1 + rest / 1e9
        assert load_time(size, 0.1, 1e9, first=1000) == pytest.approx(want)


def test_a_full_line_never_waits():
    # 5,000 bytes are on the way.
    # The rounds are 1,000, 2,000 and 4,000, and 8,000 fill the line.
    want = 0.5 * 4 + (100_000 - 7000) / 10_000
    assert load_time(100_000, 0.5, 10_000, first=1000) == pytest.approx(want)
    # Here the first round fills it already.
    assert load_time(100_000, 0.01, 10_000, first=1000) == pytest.approx(0.01 + 10)
    assert load_time(100_000, 0.1, 10_000, first=1000) == pytest.approx(0.1 + 10)


def test_the_usual_first_round_has_ten_packets():
    assert load_time(14_600, 0.2, 1e12) == pytest.approx(0.2)
    assert load_time(14_601, 0.2, 1e12) == pytest.approx(0.4)


def test_the_number_of_rounds_is_a_logarithm():
    rng = random.Random(1)
    for _ in range(200):
        size, first = rng.randrange(1, 10**9), rng.randrange(1, 10**5)
        k = 0
        while (2**k - 1) * first < size:
            k += 1
        # The line has nearly no end, so that only the trips count.
        assert load_time(size, 1.0, 1e18, first=first) == pytest.approx(k, abs=1e-6)


def test_a_better_line_is_never_slower():
    rng = random.Random(2)
    for _ in range(200):
        size, rtt, band = (
            rng.randrange(1, 10**7),
            rng.uniform(0.001, 0.3),
            rng.uniform(1e5, 1e9),
        )
        t = load_time(size, rtt, band)
        assert load_time(size, rtt, band * 2) <= t + 1e-9
        assert load_time(size, rtt / 2, band) <= t + 1e-9
        assert t >= rtt + 0 * size and t >= size / band / 2
