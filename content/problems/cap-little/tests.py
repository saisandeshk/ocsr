import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
in_progress, pool_size = mod.in_progress, mod.pool_size


def test_a_mean_by_hand():
    # Two for 3 seconds, none for 1 second, and one for 4 seconds.
    log = [(10, 13), (14, 18), (10, 13)]
    assert in_progress(log) == (pytest.approx(10 / 8), 2)


def test_who_leaves_makes_room_for_who_comes():
    log = [(0, 1), (1, 2), (2, 3), (1, 2)]
    assert in_progress(log) == (pytest.approx(4 / 3), 2)
    assert in_progress([(3, 9)]) == (1, 1)


def test_the_size_by_hand():
    # 0 for 5 seconds, 1 for 10, 2 for 3 and 3 for 2 seconds. Together 20.
    log = [(0, 5), (0, 3), (3, 5), (1, 3), (10, 20)]
    assert in_progress(log)[1] == 3
    sizes = {0: 3, 0.09: 3, 0.1: 2, 0.24: 2, 0.25: 1, 0.74: 1, 0.75: 0, 1: 0}
    assert {share: pool_size(log, share) for share in sizes} == sizes


def test_a_level_that_never_occurs():
    # The number goes from 0 to 3 at once.
    log = [(0, 1), (9, 10), (0, 1), (0, 1)]
    assert [pool_size(log, s) for s in (0, 0.05, 0.1, 0.2)] == [3, 3, 1, 0]


def test_the_law_holds_whatever_the_requests_are_like():
    rng = random.Random(1)
    for _ in range(50):
        log = []
        for _ in range(rng.randint(1, 60)):
            start = rng.choice([rng.uniform(0, 100), rng.randrange(10)])
            log.append(
                (start, start + rng.choice([rng.expovariate(1), rng.randint(1, 40)]))
            )
        before = list(log)
        span = max(e for _, e in log) - min(s for s, _ in log)
        want = sum(e - s for s, e in log) / span
        assert in_progress(log)[0] == pytest.approx(want) and log == before


def test_random_logs_against_every_single_second():
    rng = random.Random(2)
    for _ in range(100):
        log = [
            (s := rng.randrange(40), s + rng.randint(1, 15))
            for _ in range(rng.randint(1, 25))
        ]
        first, last = min(s for s, _ in log), max(e for _, e in log)
        levels = [sum(s <= t < e for s, e in log) for t in range(first, last)]
        assert in_progress(log) == (
            pytest.approx(sum(levels) / len(levels)),
            max(levels),
        )
        for share in (0, 0.011, 0.123, 0.4567, 0.9):
            size = pool_size(log, share)
            assert sum(n > size for n in levels) <= share * len(levels)
            assert size == 0 or sum(n > size - 1 for n in levels) > share * len(levels)


def test_a_long_log_is_read_quickly():
    rng = random.Random(3)
    log = [(s := rng.uniform(0, 1000), s + rng.expovariate(1)) for _ in range(200_000)]
    began = time.thread_time()
    mean, peak = in_progress(log)
    size = pool_size(log, 0.01)
    assert time.thread_time() - began < 3.5
    assert mean < size < peak
