import time

from _load import load_solution

mod = load_solution(__file__)
cycles, enough = mod.cycles, mod.enough


def cycle_by_cycle(n, sums, latency, per_cycle):
    """A core that looks in each cycle what can begin, strictly in order."""
    done_at = [0] * sums
    now = i = 0
    while i < n:
        for _ in range(per_cycle):
            if i < n and done_at[i % sums] <= now:
                done_at[i % sums] = now + latency
                i += 1
            else:
                break
        now += 1
    return max(done_at)


def test_one_sum_waits_for_every_addition():
    assert cycles(10, 1, 4, 2) == 40 and cycles(1, 1, 4, 2) == 4


def test_no_additions_take_no_time():
    assert cycles(0, 3, 4, 2) == 0


def test_two_sums_take_half_the_time():
    # Additions 0 and 1 in cycle 0, 2 and 3 in cycle 4, 4 and 5 in cycle 8,
    # done in cycle 12.
    assert cycles(6, 2, 4, 2) == 12


def test_the_places_in_a_cycle_are_limited():
    # Eight sums, but only two can begin at a time: cycles 0, 1, 2, 3,
    # and 4 more until the last is done.
    assert cycles(8, 8, 4, 2) == 7 and cycles(8, 8, 4, 1) == 11


def test_it_agrees_with_a_core_that_is_watched_in_every_cycle():
    for n in (1, 2, 7, 30, 61):
        for sums in (1, 2, 3, 5, 8, 13):
            for latency, per_cycle in ((4, 2), (3, 1), (5, 3), (1, 2)):
                assert cycles(n, sums, latency, per_cycle) == cycle_by_cycle(
                    n, sums, latency, per_cycle
                )


def test_fewer_than_enough_is_slower_and_more_brings_nothing():
    for latency, per_cycle in ((4, 2), (5, 2), (3, 1), (4, 3)):
        s = enough(latency, per_cycle)
        best = cycles(5000, 64, latency, per_cycle)
        assert (
            cycles(5000, s, latency, per_cycle)
            == best
            < cycles(5000, s - 1, latency, per_cycle)
        )


def test_a_million_additions_are_counted_quickly():
    start = time.thread_time()
    assert cycles(1_000_000, 8, 4, 2) == 500_003
    assert time.thread_time() - start < 2
