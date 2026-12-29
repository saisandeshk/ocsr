import math
import random

import pytest

from _load import load_solution

mod = load_solution(__file__)
count, hit_rate = mod.count, mod.hit_rate
stale_share, longest_ttl = mod.stale_share, mod.longest_ttl


def test_a_history_by_hand():
    requests = [1, 2, 3, 6, 7, 11, 12]
    # Misses at 1, 6 and 11. The change at 2.5 is seen by the request at 3 only.
    assert count(requests, [2.5, 9], 5) == (3, 1)
    # A change at the time of the miss is in the copy. The one at 7 is not.
    assert count(requests, [1, 7], 5) == (3, 1)


def test_a_copy_ends_exactly_after_its_time():
    assert count([0, 4.9, 5, 9.9, 10], [], 5) == (3, 0)


def test_without_a_life_everything_is_a_miss():
    assert count([1, 1, 2, 3], [1.5], 0) == (4, 0)
    assert hit_rate(50, 0) == 0 and stale_share(50, 1, 0) == 0


def test_requests_at_the_same_time_share_the_copy():
    assert count([1, 1, 1, 2, 2], [1.5], 3) == (1, 2)


def test_several_changes_make_an_answer_stale_once():
    assert count([0, 5, 6], [1, 2, 3], 10) == (1, 2)


def test_the_hit_rate_of_a_cycle():
    assert hit_rate(10, 0.1) == pytest.approx(0.5)
    assert hit_rate(2, 3) == pytest.approx(6 / 7)


def test_the_stale_share_against_a_sum_over_all_ages():
    for rate, changes, ttl in [
        (10, 0.5, 3),
        (0.2, 0.1, 40),
        (300, 2, 0.01),
        (5, 4, 100),
    ]:
        n = 200_000
        ages = ((i + 0.5) * ttl / n for i in range(n))
        integral = sum(1 - math.exp(-changes * a) for a in ages) * ttl / n
        want = rate * integral / (1 + rate * ttl)
        assert stale_share(rate, changes, ttl) == pytest.approx(want, rel=1e-6)


def test_very_rare_changes_do_not_drown_in_rounding():
    for x in (1e-9, 1e-7, 3e-6, 2e-5, 1e-4, 1e-3):
        want = hit_rate(1000, 1) * (x / 2 - x**2 / 6 + x**3 / 24)
        assert stale_share(1000, x, 1) == pytest.approx(want, rel=1e-8)


def test_the_longest_life_uses_the_limit_up():
    for rate, changes, limit in [
        (100, 1 / 600, 0.001),
        (1, 1, 0.3),
        (0.01, 5, 0.9),
        (50, 1e-6, 0.01),
    ]:
        ttl = longest_ttl(rate, changes, limit)
        assert stale_share(rate, changes, ttl) == pytest.approx(limit, rel=1e-6)
        assert (
            stale_share(rate, changes, ttl * 0.99)
            < limit
            < stale_share(rate, changes, ttl * 1.01)
        )


def test_a_long_random_history_agrees_with_the_formulas():
    rng = random.Random(11)
    for rate, changes, ttl in [(4, 0.2, 2.0), (1, 1, 1.0), (20, 0.05, 5.0)]:
        end = 60_000 / rate
        times = []
        for r in (rate, changes):
            t, all_ = 0.0, []
            while (t := t + rng.expovariate(r)) < end:
                all_.append(t)
            times.append(all_)
        misses, stale = count(*times, ttl)
        n = len(times[0])
        assert 1 - misses / n == pytest.approx(hit_rate(rate, ttl), abs=0.012)
        assert stale / n == pytest.approx(stale_share(rate, changes, ttl), abs=0.02)
