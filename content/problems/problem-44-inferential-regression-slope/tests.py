import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
slope, planned_error = mod.slope, mod.planned_error


def test_a_small_example_by_hand():
    # Slope 0.5, residuals -0.5, 1, -0.5: their squares add up to 1.5,
    # over N - 2 = 1 and S = 2.
    b, error, p = slope(np.array([0.0, 1.0, 2.0]), np.array([0.0, 2.0, 1.0]))
    assert b == pytest.approx(0.5) and error == pytest.approx(np.sqrt(1.5 / 2))
    assert p == pytest.approx(2 * stats.t.sf(0.5 / np.sqrt(0.75), 1))


def test_it_agrees_with_scipy():
    rng = np.random.default_rng(1)
    for n in (3, 8, 200):
        x, y = rng.uniform(-3, 9, n), rng.normal(size=n)
        want = stats.linregress(x, y)
        assert slope(x, y) == pytest.approx((want.slope, want.stderr, want.pvalue))


def test_a_falling_line_has_a_small_p_as_well():
    x = np.arange(20.0)
    noise = np.random.default_rng(2).normal(0, 0.5, 20)
    up, down = slope(x, x + noise), slope(x, -x - noise)
    assert (
        down[0] == pytest.approx(-up[0])
        and down[2] == pytest.approx(up[2])
        and up[2] < 1e-10
    )


def test_moving_the_points_changes_nothing():
    rng = np.random.default_rng(3)
    x, y = rng.normal(size=30), rng.normal(size=30)
    assert slope(x + 1000, y - 50) == pytest.approx(slope(x, y))


def test_the_planned_error_needs_no_data():
    assert planned_error(np.array([0.0, 10.0]), 1.0) == pytest.approx(1 / np.sqrt(50))
    assert planned_error(np.linspace(0, 10, 10), 3.0) == pytest.approx(
        3 * planned_error(np.linspace(0, 10, 10), 1.0)
    )


def test_the_ends_are_better_than_the_middle():
    even, ends = np.linspace(0, 10, 10), np.array([0.0] * 5 + [10.0] * 5)
    assert planned_error(ends, 1) / planned_error(even, 1) == pytest.approx(
        np.sqrt(101.85185 / 250), abs=1e-4
    )


def test_many_experiments_scatter_as_planned():
    rng = np.random.default_rng(4)
    x = np.array([0.0, 1.0, 2.0, 7.0, 9.0])
    found = [slope(x, 4 - 2 * x + rng.normal(0, 1.5, 5)) for _ in range(4000)]
    assert np.std([b for b, _, _ in found]) == pytest.approx(
        planned_error(x, 1.5), rel=0.05
    )
    assert np.mean([b for b, _, _ in found]) == pytest.approx(-2, abs=0.02)


def test_without_a_slope_one_in_twenty_looks_like_one():
    rng = np.random.default_rng(5)
    p = [slope(np.arange(12.0), rng.normal(size=12))[2] for _ in range(4000)]
    assert np.mean(np.array(p) < 0.05) == pytest.approx(0.05, abs=0.012)
