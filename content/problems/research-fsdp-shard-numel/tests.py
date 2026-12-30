import random

import pytest
from _load import load_solution

_module = load_solution(__file__)
forward_seconds = _module.forward_seconds
fewest_slots = _module.fewest_slots


def by_ticks(compute, fetch, slots):
    """Whole seconds, one after the other: who works on what?"""
    n, time = len(compute), 0
    to_fetch, to_compute, fetching, computing = 0, 0, None, None
    ready, done = 0, 0
    while done < n:
        # Whatever takes no time happens at once.
        moved = True
        while moved:
            moved = False
            if fetching == 0:
                fetching, ready, moved = None, ready + 1, True
            if computing == 0:
                computing, done, moved = None, done + 1, True
            if fetching is None and to_fetch < n and to_fetch - done < slots:
                fetching, to_fetch, moved = fetch[to_fetch], to_fetch + 1, True
            if computing is None and to_compute < ready:
                computing, to_compute, moved = compute[to_compute], to_compute + 1, True
        if done == n:
            break
        time += 1
        fetching = fetching - 1 if fetching else fetching
        computing = computing - 1 if computing else computing
    return time


def test_a_single_layer():
    assert forward_seconds([2.0], [3.0], 1) == pytest.approx(5.0)


def test_with_one_slot_nothing_overlaps():
    assert forward_seconds([1.0, 2.0, 3.0], [4.0, 5.0, 6.0], 1) == pytest.approx(21.0)


def test_with_two_slots_only_the_first_fetch_is_seen():
    assert forward_seconds([3.0] * 10, [2.0] * 10, 2) == pytest.approx(2.0 + 30.0)


def test_a_slow_network_sets_the_time():
    assert forward_seconds([1.0] * 10, [4.0] * 10, 2) == pytest.approx(41.0)
    assert forward_seconds([1.0] * 10, [4.0] * 10, 10) == pytest.approx(41.0)


def test_a_slot_is_taken_until_the_computation_ends():
    # The third fetch has to wait until the first layer is computed, at 11.
    assert forward_seconds([10.0, 1.0, 1.0], [1.0, 1.0, 5.0], 2) == pytest.approx(17.0)
    assert forward_seconds([10.0, 1.0, 1.0], [1.0, 1.0, 5.0], 3) == pytest.approx(13.0)


def test_more_slots_than_layers_change_nothing():
    assert forward_seconds([1.0, 2.0], [2.0, 1.0], 99) == forward_seconds(
        [1.0, 2.0], [2.0, 1.0], 2
    )


def test_random_passes_against_a_clock():
    rng = random.Random(0)
    for _ in range(300):
        n = rng.randint(1, 8)
        compute, fetch = (
            [rng.randint(0, 6) for _ in range(n)],
            [rng.randint(0, 6) for _ in range(n)],
        )
        slots = rng.randint(1, 5)
        assert forward_seconds(compute, fetch, slots) == pytest.approx(
            by_ticks(compute, fetch, slots)
        )


def test_the_fewest_slots_for_the_best_time():
    assert fewest_slots([2.0], [9.0]) == 1
    assert fewest_slots([2.0, 2.0, 2.0], [0.0, 0.0, 0.0]) == 1
    assert fewest_slots([3.0] * 8, [1.0] * 8) == 2
    assert fewest_slots([2.0] * 6, [0.5, 0.5, 0.5, 0.5, 7.0, 0.5]) == 5


def test_a_difference_of_rounding_does_not_count():
    compute, fetch = [0.3, 0.1, 0.2, 0.7, 0.1], [0.1] * 5
    assert fewest_slots(compute, fetch) == 2
    # With three slots, the last layer waits for the first one to end, at 0.5 + 0.3.
    # That is no later than the end of the third fetch, at 0.5 + 0.2 + 0.1.
    assert fewest_slots([0.3, 0.1, 0.1, 0.5], [0.5, 0.2, 0.1, 0.3]) == 3
