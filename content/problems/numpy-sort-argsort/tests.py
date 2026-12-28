import time

import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
places, mean_ranks, spearman = mod.places, mod.mean_ranks, mod.spearman


def test_equal_ones_share_the_better_place():
    assert places(np.array([90, 80, 80, 70])).tolist() == [1, 2, 2, 4]
    assert places(np.array([5, 5, 5])).tolist() == [1, 1, 1] and places(
        np.array([1.5])
    ).tolist() == [1]


def test_the_place_does_not_depend_on_the_order_of_the_rows():
    s = np.random.default_rng(1).integers(0, 9, 40)
    turned = np.random.default_rng(2).permutation(40)
    assert (
        np.array_equal(places(s)[turned], places(s[turned]))
        and places(s).dtype.kind == "i"
    )


def test_equal_ones_share_the_mean_rank():
    assert mean_ranks(np.array([10.0, 30.0, 20.0, 20.0])).tolist() == [1, 4, 2.5, 2.5]
    assert mean_ranks(np.array([7, 7, 7, 7])).tolist() == [2.5] * 4


def test_ranks_agree_with_scipy():
    x = np.random.default_rng(3).integers(-5, 6, 200)
    assert (
        mean_ranks(x) == pytest.approx(stats.rankdata(x))
        and places(x).tolist() == stats.rankdata(-x, "min").tolist()
    )


def test_any_rising_curve_has_the_correlation_one():
    x = np.random.default_rng(4).normal(size=50)
    assert spearman(x, x**3) == pytest.approx(1) and spearman(
        x, -np.exp(x)
    ) == pytest.approx(-1)


def test_the_correlation_with_equal_values_agrees_with_scipy():
    rng = np.random.default_rng(5)
    x, y = rng.integers(0, 6, 300), rng.integers(0, 4, 300) + rng.integers(0, 2, 300)
    assert spearman(x, y) == pytest.approx(stats.spearmanr(x, y).statistic)


def test_one_wild_value_hardly_matters():
    rng = np.random.default_rng(6)
    x = rng.normal(size=100)
    y = x + 0.1 * rng.normal(size=100)
    before = spearman(x, y)
    y[0] = 1e9
    assert abs(np.corrcoef(x, y)[0, 1]) < 0.5 and spearman(x, y) > 0.9 and before > 0.98


def test_large_arrays_are_quick_and_stay_as_they_are():
    x = np.random.default_rng(7).integers(0, 1000, 300_000)
    before = x.copy()
    start = time.thread_time()
    places(x)
    spearman(x, x[::-1])
    assert time.thread_time() - start < 2 and np.array_equal(x, before)
