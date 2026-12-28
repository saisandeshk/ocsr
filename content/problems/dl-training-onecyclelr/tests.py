import math

import pytest

from _load import load_solution

_module = load_solution(__file__)
glide = _module.glide
one_cycle = _module.one_cycle


def test_the_glide_at_five_places():
    got = [glide(2.0, 6.0, share) for share in (0, 1 / 3, 0.5, 2 / 3, 1)]
    assert got == pytest.approx([2, 3, 4, 5, 6])
    assert glide(6.0, 2.0, 1 / 3) == pytest.approx(5)


def test_the_first_the_highest_and_the_last_step():
    # The peak of 40 steps lies at step 11.
    assert one_cycle(0, 40, 0.5) == pytest.approx((0.02, 0.95), rel=1e-9)
    assert one_cycle(11, 40, 0.5) == pytest.approx((0.5, 0.85), rel=1e-9)
    assert one_cycle(39, 40, 0.5) == pytest.approx((0.000002, 0.95), rel=1e-9)


def test_half_way_up_and_half_way_down():
    # With 30 steps, the peak lies at 8, and the way down takes 21 more.
    assert one_cycle(4, 30, 1.0) == pytest.approx((0.52, 0.9), rel=1e-9)
    lr, momentum = one_cycle(15, 30, 1.0)
    low = 1 / 25e4
    assert lr == pytest.approx(
        low + (1 - low) * 0.75, rel=1e-9
    ) and momentum == pytest.approx(0.875, rel=1e-9)


def test_a_peak_between_two_steps():
    # With 15 steps, it lies at 3.5, and the way down takes 10.5.
    up, down = one_cycle(3, 15, 1.0), one_cycle(4, 15, 1.0)
    assert up[1] == pytest.approx(
        0.85 + 0.05 * (1 + math.cos(math.pi * 3 / 3.5)), rel=1e-9
    )
    assert down[1] == pytest.approx(
        0.95 - 0.05 * (1 + math.cos(math.pi * 0.5 / 10.5)), rel=1e-9
    )


def test_up_and_then_down_again():
    lrs = [one_cycle(s, 200, 3.0)[0] for s in range(200)]
    assert (
        lrs.index(max(lrs)) == 59
        and lrs[:60] == sorted(lrs[:60])
        and lrs[59:] == sorted(lrs[59:], reverse=True)
    )


def test_rate_and_momentum_move_against_each_other():
    pairs = [one_cycle(s, 57, 0.1) for s in range(57)]
    for (a, m), (b, n) in zip(pairs, pairs[1:]):
        assert (b - a) * (n - m) < 0


def test_the_peak_scales_the_whole_curve():
    for s in (0, 3, 17, 24):
        assert one_cycle(s, 25, 8.0)[0] == pytest.approx(
            8 * one_cycle(s, 25, 1.0)[0], rel=1e-9
        )
        assert one_cycle(s, 25, 8.0)[1] == one_cycle(s, 25, 1.0)[1]
