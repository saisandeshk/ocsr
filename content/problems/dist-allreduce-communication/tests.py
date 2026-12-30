import math

import pytest
from solution import bundled_seconds, crossover, doubling_seconds, ring_seconds

NET = dict(latency=2.0, bandwidth=10.0)


def test_the_ring_sends_small_pieces_in_many_steps():
    # Six steps, each 2 seconds and a quarter of 80 bytes
    assert ring_seconds(4, 80, **NET) == pytest.approx(6 * (2 + 2))


def test_doubling_sends_everything_in_few_steps():
    assert doubling_seconds(4, 80, **NET) == pytest.approx(2 * (2 + 8))
    assert doubling_seconds(16, 80, **NET) == pytest.approx(4 * (2 + 8))


def test_a_single_card_needs_no_time():
    assert ring_seconds(1, 1000, **NET) == doubling_seconds(1, 1000, **NET) == 0


def test_doubling_needs_a_power_of_two():
    for P in (3, 6, 12):
        with pytest.raises(ValueError):
            doubling_seconds(P, 10, **NET)
    assert ring_seconds(3, 30, **NET) == pytest.approx(4 * 3)


def test_both_ways_meet_at_the_crossover():
    for P in (4, 8, 64):
        n = crossover(P, **NET)
        assert ring_seconds(P, n, **NET) == pytest.approx(doubling_seconds(P, n, **NET))
        assert ring_seconds(P, 2 * n, **NET) < doubling_seconds(P, 2 * n, **NET)
        assert ring_seconds(P, n / 2, **NET) > doubling_seconds(P, n / 2, **NET)


def test_for_two_cards_the_ring_never_wins():
    assert crossover(2, **NET) == math.inf


def test_bundles_are_filled_in_order():
    # 3 + 4, then 5 + 2, then 1. With two cards, doubling takes 2 + n / 10 for each.
    assert bundled_seconds(2, [3, 4, 5, 2, 1], 7, **NET) == pytest.approx(
        3 * 2 + 15 / 10
    )


def test_a_bundle_may_be_exactly_full():
    assert bundled_seconds(2, [4, 4, 4], 8, **NET) == pytest.approx(2 * 2 + 1.2)


def test_a_large_gradient_travels_alone():
    assert bundled_seconds(2, [1, 100, 1], 8, **NET) == pytest.approx(3 * 2 + 10.2)
    # Nothing is sent before the first one, even if it is the large one.
    assert bundled_seconds(2, [100, 1], 8, **NET) == pytest.approx(2 * 2 + 10.1)


def test_each_bundle_takes_the_faster_way():
    small, large = 1.0, 1e6
    total = bundled_seconds(8, [small, large], 10, **NET)
    assert total == pytest.approx(
        doubling_seconds(8, small, **NET) + ring_seconds(8, large, **NET)
    )
