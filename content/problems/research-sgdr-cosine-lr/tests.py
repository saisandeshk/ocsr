import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
sgdr_lr, snapshots = _module.sgdr_lr, _module.snapshots


def written_out(T0, Tmult, cycles, low, high):
    """All rates of the first cycles, one after the other."""
    return [
        low + (high - low) * (1 + math.cos(math.pi * s / length)) / 2
        for length in (T0 * Tmult**i for i in range(cycles))
        for s in range(length)
    ]


def test_the_rates_of_a_first_cycle():
    assert np.allclose(
        [sgdr_lr(t, 4, 2, 0.0, 1.0) for t in range(4)], [1, 0.853553, 0.5, 0.146447]
    )


def test_each_restart_goes_back_to_the_top():
    for t in (0, 10, 30, 70, 150, 310):
        assert sgdr_lr(t, 10, 2, 0.1, 0.9) == 0.9
        assert t == 0 or sgdr_lr(t - 1, 10, 2, 0.1, 0.9) < 0.13


def test_all_rates_agree_with_cycles_written_out():
    for T0, Tmult, cycles in ((3, 1, 5), (1, 2, 6), (5, 3, 4), (7, 2, 3)):
        want = written_out(T0, Tmult, cycles, 0.02, 0.5)
        assert np.allclose(
            [sgdr_lr(t, T0, Tmult, 0.02, 0.5) for t in range(len(want))], want
        )


def test_borders_far_out_are_exact():
    # Cycle 40 begins at 2^40 - 1. A logarithm would round here.
    for i in (20, 30, 40, 50):
        assert sgdr_lr(2**i - 1, 1, 2, 0.0, 1.0) == 1.0
        assert sgdr_lr(2**i - 2, 1, 2, 0.0, 1.0) < 1e-6
    assert (
        sgdr_lr(3**20, 1, 3, 0.0, 1.0) < 1.0
        and sgdr_lr((3**20 - 1) // 2, 1, 3, 0.0, 1.0) == 1.0
    )


def test_the_snapshots_are_taken_at_the_ends():
    seen = []

    def grad(w):
        seen.append(w.copy())
        return np.array([1.0, -2.0])

    got = snapshots(np.array([0.0, 10.0]), grad, 2, 3, 3, 0.1, 0.7)
    rates = np.cumsum(written_out(2, 3, 3, 0.1, 0.7))
    assert got.shape == (3, 2) and len(seen) == 26
    assert np.allclose(got[:, 0], -rates[[1, 7, 25]]) and np.allclose(
        got[:, 1], 10 + 2 * rates[[1, 7, 25]]
    )


def test_the_weights_go_on_after_a_restart():
    # The loss w^2 / 2: every step multiplies by one minus the rate.
    got = snapshots(np.array([1.0]), lambda w: w, 3, 1, 4, 0.0, 0.5)
    once = np.prod([1 - r for r in written_out(3, 1, 1, 0.0, 0.5)])
    assert np.allclose(got[:, 0], once ** np.arange(1, 5))


def test_a_restart_leaves_a_shallow_minimum():
    # Waves on the floor of a valley.
    # The start lies in a high wave, and the ends get lower.
    loss = lambda x: 0.05 * x**2 + 0.6 * np.sin(3 * x)
    starts = np.linspace(4, 9, 200)
    got = snapshots(starts, lambda x: 0.1 * x + 1.8 * np.cos(3 * x), 10, 2, 4, 0.0, 1.0)
    means = loss(got).mean(axis=1)
    assert means[0] > means[1] > means[2] and loss(got).min(axis=0).mean() < means[-1]


def test_the_start_stays_and_no_cycles_give_nothing():
    w = np.array([1.0, 2.0])
    snapshots(w, lambda w: w, 2, 2, 2, 0.0, 0.5)
    assert np.array_equal(w, [1, 2]) and snapshots(
        w, lambda w: w, 2, 2, 0, 0.0, 0.5
    ).shape == (0, 2)
