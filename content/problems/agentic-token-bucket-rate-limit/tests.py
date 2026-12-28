import random

import pytest

from _load import load_solution

Bucket = load_solution(__file__).Bucket


class Clock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def new(rate, burst, now=1000.0):
    clock = Clock(now)
    return Bucket(rate, burst, clock), clock


def test_a_full_bucket_allows_a_burst():
    bucket, _ = new(rate=2, burst=5)
    assert [bucket.take() for _ in range(5)] == [0.0] * 5
    assert bucket.take() == pytest.approx(0.5)


def test_tokens_come_back_at_the_rate():
    bucket, clock = new(rate=4, burst=10)
    bucket.take(10)
    clock.now += 0.5
    assert [bucket.take(), bucket.take()] == [
        0.0,
        0.0,
    ] and bucket.take() == pytest.approx(0.25)


def test_the_bucket_does_not_overflow():
    bucket, clock = new(rate=2, burst=3)
    clock.now += 10_000
    assert [bucket.take() for _ in range(3)] == [0.0] * 3 and bucket.take() > 0


def test_parts_of_a_token_add_up():
    bucket, clock = new(rate=1, burst=1)
    bucket.take()
    for _ in range(3):
        clock.now += 0.25
        assert bucket.take() > 0
    clock.now += 0.25
    assert bucket.take() == 0.0


def test_a_refused_request_costs_nothing():
    bucket, _ = new(rate=2, burst=5)
    bucket.take(3)
    assert [bucket.take(4) for _ in range(20)] == pytest.approx([1.0] * 20)
    assert bucket.take(2) == 0.0


def test_the_wait_is_neither_too_short_nor_too_long():
    rng = random.Random(0)
    for _ in range(300):
        rate, burst = rng.uniform(0.1, 50), rng.uniform(1, 40)
        bucket, clock = new(rate, burst, rng.uniform(0, 1e6))
        bucket.take(burst * rng.uniform(0.5, 1))
        cost = burst * rng.uniform(0.6, 1)
        wait, start = bucket.take(cost), clock.now
        if wait:
            clock.now = start + 0.99 * wait - 1e-6
            assert bucket.take(cost) > 0, "it could have come earlier"
            clock.now = start + wait + 1e-6
            assert bucket.take(cost) == 0.0, "it came back in time and was refused"


def test_a_cost_above_the_burst_is_an_error():
    bucket, _ = new(rate=2, burst=5)
    with pytest.raises(ValueError):
        bucket.take(5.5)
    assert bucket.take(5) == 0.0


def test_in_the_long_run_the_rate_decides():
    bucket, clock = new(rate=3, burst=10)
    allowed = 0
    for _ in range(10_000):  # ten requests per second, for 1000 seconds
        clock.now += 0.1
        allowed += bucket.take() == 0.0
    assert 2995 <= allowed <= 3010
