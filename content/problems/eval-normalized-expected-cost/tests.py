import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
miss_share, cost_lines, best_ranges = mod.miss_share, mod.cost_lines, mod.best_ranges


NEVER, ALWAYS = [1.0, 0.0], [0.0, 1.0]


def test_frequency_and_price_in_one_number():
    assert miss_share(0.5, 3, 3) == 0.5 and miss_share(0.1, 9, 1) == pytest.approx(0.5)
    assert (
        miss_share(0.2, 1, 1) == pytest.approx(0.2)
        and type(miss_share(0.2, 5, 1)) is float
    )


def test_a_line_from_false_alarms_to_misses():
    got = cost_lines(
        np.array([[0.4, 0.1], NEVER, ALWAYS]), np.array([0.0, 0.5, 1.0, 0.2])
    )
    assert np.allclose(
        got, [[0.1, 0.25, 0.4, 0.16], [0, 0.5, 1, 0.2], [1, 0.5, 0, 0.8]]
    )


def test_the_line_is_the_true_cost_over_the_worst_one():
    rng = np.random.default_rng(0)
    for _ in range(10):
        p, miss, false, m, f = rng.random(5) + 1e-3
        p = p / 2
        cost = (p * m * miss + (1 - p) * f * false) / (p * miss + (1 - p) * false)
        assert cost_lines(np.array([[m, f]]), np.array([miss_share(p, miss, false)]))[
            0, 0
        ] == pytest.approx(cost)


def test_never_and_always_share_the_range():
    got = best_ranges(np.array([NEVER, ALWAYS]))
    assert got == [(0, 0.0, 0.5), (1, 0.5, 1.0)] and [type(v) for v in got[0]] == [
        int,
        float,
        float,
    ]


def test_a_good_model_takes_the_middle():
    got = best_ranges(np.array([NEVER, ALWAYS, [0.2, 0.2]]))
    assert [m for m, _, _ in got] == [0, 2, 1] and np.allclose(
        [r[1:] for r in got], [[0, 0.2], [0.2, 0.8], [0.8, 1]]
    )


def test_a_single_model_and_one_that_always_wins():
    assert best_ranges(np.array([[0.3, 0.6]])) == [(0, 0.0, 1.0)]
    assert best_ranges(np.array([[0.3, 0.6], [0.2, 0.1], [0.9, 0.2]])) == [
        (1, 0.0, 1.0)
    ]


def test_equal_models_give_the_range_to_the_first():
    got = best_ranges(np.array([[0.5, 0.5], NEVER, [0.5, 0.5], NEVER]))
    assert [m for m, _, _ in got] == [1, 0] and got[0][2] == pytest.approx(0.5)


def test_a_model_that_is_cheapest_at_one_point_only_has_no_range():
    # All three lines meet at (0.5, 0.5).
    got = best_ranges(np.array([[0.5, 0.5], ALWAYS, NEVER]))
    assert got == [(2, 0.0, 0.5), (1, 0.5, 1.0)]


def test_the_ranges_agree_with_a_fine_grid():
    rng = np.random.default_rng(1)
    s = np.linspace(0, 1, 2001)
    for _ in range(15):
        rates = rng.random((6, 2))
        ranges = best_ranges(rates)
        assert ranges[0][1] == 0.0 and ranges[-1][2] == 1.0
        assert all(a[2] == b[1] and a[0] != b[0] for a, b in zip(ranges, ranges[1:]))
        costs = cost_lines(rates, s)
        for model, start, end in ranges:
            inside = (s > start) & (s < end)
            assert np.allclose(costs[model, inside], costs[:, inside].min(axis=0))


def test_the_rates_stay_as_they_are():
    rates = np.array([NEVER, ALWAYS, [0.1, 0.4]])
    copy = rates.copy()
    best_ranges(rates)
    cost_lines(rates, np.array([0.3]))
    assert np.array_equal(rates, copy)
