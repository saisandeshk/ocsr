import random

import pytest
from _load import load_solution

_module = load_solution(__file__)
finish_time = _module.finish_time
best_bucket = _module.best_bucket


def test_one_layer_has_nothing_to_hide_behind():
    assert finish_time([2.0], [100], 1, 0.5, 50.0) == pytest.approx(2.0 + 0.5 + 2.0)


def test_a_fast_network_shows_only_the_last_bucket():
    # Each layer takes 3 s, each transfer 1 s.
    assert finish_time([3.0] * 4, [10] * 4, 1, 0.0, 10.0) == pytest.approx(13.0)


def test_a_slow_network_makes_the_buckets_wait():
    # The first one leaves after 1 s, and then four transfers of 5 s follow each other.
    assert finish_time([1.0] * 4, [50] * 4, 1, 0.0, 10.0) == pytest.approx(21.0)


def test_a_bucket_leaves_when_it_is_full():
    # 30 + 30 bytes reach 50, then 30 + 30 again: transfers of 7 s from 2 s on,
    # and from 9 s on.
    assert finish_time([1.0] * 4, [30] * 4, 50, 1.0, 10.0) == pytest.approx(16.0)


def test_exactly_full_is_full():
    assert finish_time([1.0, 1.0, 5.0], [20, 30, 10], 50, 0.0, 10.0) == pytest.approx(
        8.0
    )


def test_what_is_left_at_the_end_is_sent_too():
    # A bucket of 40 after 2 s, and the 20 that are left after 10 s.
    assert finish_time([1.0, 1.0, 8.0], [20, 20, 20], 40, 1.0, 10.0) == pytest.approx(
        13.0
    )


def test_one_huge_bucket_waits_for_the_whole_backward_pass():
    assert finish_time([1.0, 2.0, 3.0], [5, 6, 7], 1e9, 0.5, 1.0) == pytest.approx(
        6.0 + 0.5 + 18.0
    )


def test_the_backward_pass_can_be_the_last_to_end():
    assert finish_time([1.0, 9.0], [10, 0], 10, 0.5, 10.0) == pytest.approx(10.0)
    assert finish_time([1.0, 9.0], [0, 0], 10, 0.5, 10.0) == pytest.approx(10.0)


def test_random_steps_against_a_walk_over_the_buckets():
    rng = random.Random(0)
    for _ in range(200):
        n = rng.randint(1, 12)
        compute, sizes = (
            [rng.randint(0, 5) for _ in range(n)],
            [rng.randint(1, 9) for _ in range(n)],
        )
        bucket, latency = rng.randint(1, 25), rng.randint(0, 3)
        ready, group = [], []
        for i, s in enumerate(sizes):
            group.append(s)
            if sum(group) >= bucket or i == n - 1:
                ready.append((sum(compute[: i + 1]), sum(group)))
                group = []
        # The end is the longest chain: a bucket that leaves at once,
        # and all that follow it.
        chains = [
            t + sum(latency + s / 2 for _, s in ready[k:])
            for k, (t, _) in enumerate(ready)
        ]
        assert finish_time(compute, sizes, bucket, latency, 2.0) == pytest.approx(
            max(chains)
        )


def test_the_best_size_and_the_smallest_of_equal_ones():
    compute, sizes = [1.0] * 6, [100] * 6
    assert best_bucket(compute, sizes, [600, 300, 200, 1], 1.0, 200.0) == 200
    assert best_bucket(compute, sizes, [900, 700, 800], 1.0, 200.0) == 700
    assert best_bucket(compute, sizes, [600, 1], 0.0, 1e9) == 1
