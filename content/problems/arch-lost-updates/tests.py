import math
import random
import time

import pytest

from _load import load_solution

mod = load_solution(__file__)
lost, expected, highest_rate = mod.lost, mod.expected, mod.highest_rate


def slowly(updates, latency):
    count = 0
    for i, (t, server, key) in enumerate(updates):
        count += any(
            k == key and s != server and u - t < latency for u, s, k in updates[i + 1 :]
        )
    return count


def test_only_the_earlier_one_of_two_is_lost():
    assert lost([(0.0, 1, "a"), (0.5, 2, "a")], 1) == 1
    assert lost([(0.0, 1, "a"), (0.5, 2, "b")], 1) == 0
    assert lost([(0.0, 1, "a"), (0.5, 1, "a")], 1) == 0
    assert lost([], 1) == 0


def test_the_exact_latency_is_enough():
    assert lost([(0.0, 1, "a"), (1.0, 2, "a")], 1) == 0
    assert lost([(3.0, 1, "a"), (3.0, 2, "a")], 1) == 1


def test_an_update_counts_only_once():
    updates = [(0.0, 1, "a"), (0.1, 2, "a"), (0.2, 3, "a"), (0.3, 4, "a")]
    assert lost(updates, 1) == 3


def test_a_server_that_writes_several_times_in_a_row():
    updates = [
        (0.0, 1, "a"),
        (0.1, 1, "a"),
        (0.2, 1, "a"),
        (0.3, 2, "a"),
        (5.0, 1, "a"),
    ]
    assert lost(updates, 0.25) == 2 and lost(updates, 1) == 3


def test_random_logs_against_all_pairs():
    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(1, 25)
        times = sorted(rng.randrange(20) for _ in range(n))
        updates = [(t, rng.randrange(3), rng.randrange(3)) for t in times]
        for latency in (1, 3, 8):
            assert lost(updates, latency) == slowly(updates, latency)


def test_a_single_popular_key_is_no_problem():
    updates = [(i / 1000, i // 7 % 2, 0) for i in range(100_000)]
    began = time.thread_time()
    # The servers take turns after seven updates. Only the last five are not lost.
    assert lost(updates, 5) == 99_995
    assert time.thread_time() - began < 0.6


def test_the_formula_agrees_with_dice():
    rng = random.Random(2)
    rate, servers, keys, latency, seconds = 500, 3, 40, 0.05, 60
    times = sorted(rng.uniform(0, seconds) for _ in range(rate * seconds))
    updates = [(t, rng.randrange(servers), rng.randrange(keys)) for t in times]
    measured = lost(updates, latency) / seconds
    assert expected(rate, servers, keys, latency) == pytest.approx(measured, rel=0.04)


def test_the_square_and_its_end():
    small = expected(10, 4, 10_000, 0.1)
    assert small == pytest.approx(10 * 10 * 0.1 / 10_000 * 3 / 4, rel=1e-3)
    assert expected(20, 4, 10_000, 0.1) == pytest.approx(4 * small, rel=1e-3)
    # Never more than there are, and nothing with a single server.
    assert expected(1e6, 4, 1, 1) == pytest.approx(1e6)
    assert expected(1000, 1, 5, 1) == 0
    assert expected(1e-3, 2, 10**9, 1e-3) == pytest.approx(5e-19, rel=1e-6)


def test_the_highest_rate_leads_back_to_what_is_allowed():
    for servers, keys, latency, allowed in (
        (2, 1000, 0.1, 1),
        (9, 10**6, 0.02, 1e-4),
        (3, 5, 2, 70),
    ):
        rate = highest_rate(servers, keys, latency, allowed)
        for change, sign in ((1 - 2e-6, -1), (1 + 2e-6, 1)):
            value = expected(rate * change, servers, keys, latency)
            assert math.copysign(1, value - allowed) == sign
