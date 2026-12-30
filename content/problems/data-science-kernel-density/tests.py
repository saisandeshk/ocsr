import time

import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
density, bandwidth, hills = mod.density, mod.bandwidth, mod.hills


def test_one_value_makes_one_bell():
    grid = np.array([1.0, 3.0, 5.0])
    assert density(np.array([3.0]), grid, 2.0) == pytest.approx(
        stats.norm(3, 2).pdf(grid)
    )


def test_two_values_make_the_mean_of_two_bells():
    got = density(np.array([0.0, 4.0]), np.array([0.0, 1.0]), 1.0)
    p = stats.norm.pdf
    assert got == pytest.approx([(p(0) + p(4)) / 2, (p(1) + p(3)) / 2])


def test_the_area_is_one_for_every_width():
    x, grid = np.random.default_rng(1).normal(size=70), np.linspace(-15, 15, 4001)
    for h in (0.05, 0.4, 2.0):
        assert np.trapezoid(density(x, grid, h), grid) == pytest.approx(1, abs=1e-6)


def test_the_rule_of_silverman():
    x = np.random.default_rng(2).normal(size=500)
    q1, q3 = np.percentile(x, [25, 75])
    assert bandwidth(x) == pytest.approx(
        0.9 * min(np.std(x, ddof=1), (q3 - q1) / 1.34) * 500**-0.2
    )
    # One wild value moves the standard deviation,
    # and the rule takes the other measure then.
    assert bandwidth(np.append(x, 1000.0)) == pytest.approx(
        0.9 * (q3 - q1) / 1.34 * 501**-0.2, rel=0.02
    )
    # With values at two places the quartiles are far apart,
    # and the standard deviation is the smaller one.
    two = np.array([0.0] * 10 + [1.0] * 10)
    assert bandwidth(two) == pytest.approx(0.9 * np.std(two, ddof=1) * 20**-0.2)


def test_hills_are_higher_than_both_neighbors():
    grid = np.arange(8.0)
    assert hills(grid, np.array([0, 2, 1, 1, 3, 5, 4, 6.0])).tolist() == [1, 5]
    assert hills(grid, np.arange(8.0)).tolist() == []
    # Neither of two equal places is higher than the other.
    assert hills(np.arange(4.0), np.array([0, 1, 1, 0.0])).tolist() == []


def test_a_wide_bell_hides_the_second_hill():
    x, grid = np.r_[np.full(9, 0.0), np.full(9, 3.0)], np.linspace(-5, 8, 1301)
    assert hills(grid, density(x, grid, 0.5)) == pytest.approx([0, 3], abs=0.02)
    # Two equal bells become one when they are no further apart than twice their width.
    assert len(hills(grid, density(x, grid, 1.6))) == 1


def test_it_agrees_with_scipy():
    x, grid = np.random.default_rng(4).gamma(2, size=300), np.linspace(-1, 9, 50)
    kde = stats.gaussian_kde(x, bw_method=0.3 / x.std(ddof=1))
    assert density(x, grid, 0.3) == pytest.approx(kde(grid))


def test_many_values_and_places_are_quick():
    x, grid = np.random.default_rng(5).normal(size=2000), np.linspace(-4, 4, 1000)
    start = time.thread_time()
    density(x, grid, 0.2)
    assert time.thread_time() - start < 0.8
