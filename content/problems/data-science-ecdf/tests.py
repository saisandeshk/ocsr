import time

import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
share_up_to, largest_gap = mod.share_up_to, mod.largest_gap


def test_equal_values_count_as_well():
    got = share_up_to(
        np.array([1.0, 2.0, 2.0, 5.0]), np.array([0, 1, 1.5, 2, 4.9, 5, 9])
    )
    assert got.tolist() == [0, 0.25, 0.25, 0.75, 0.75, 1, 1]


def test_the_values_can_be_in_any_order():
    x = np.array([5.0, 1.0, 3.0])
    assert share_up_to(x, np.array([3.0, 1.0])) == pytest.approx([2 / 3, 1 / 3])
    assert x.tolist() == [5, 1, 3]


def test_the_gap_of_two_small_samples():
    assert largest_gap(np.array([1.0, 2.0]), np.array([1.5, 3.0])) == (0.5, 1.0)
    # At 2, one curve is at 1 and the other at a half.
    assert largest_gap(np.array([1.0, 2.0]), np.array([1.0, 3.0])) == (0.5, 2.0)


def test_samples_that_do_not_overlap_have_the_gap_one():
    assert largest_gap(np.array([1.0, 2.0, 3.0]), np.array([7.0, 8.0])) == (1.0, 3.0)
    assert largest_gap(np.array([7.0, 8.0]), np.array([1.0, 2.0, 3.0])) == (1.0, 3.0)


def test_equal_samples_have_no_gap():
    x = np.array([4.0, 2.0, 2.0])
    assert largest_gap(x, x[::-1]) == (0.0, 2.0)


def test_samples_of_different_lengths_agree_with_scipy():
    rng = np.random.default_rng(1)
    for n, m in ((7, 90), (300, 200), (41, 41)):
        x, y = rng.normal(size=n).round(1), rng.normal(0.3, 1.5, size=m).round(1)
        want = stats.ks_2samp(x, y)
        gap, place = largest_gap(x, y)
        assert gap == pytest.approx(want.statistic)
        assert abs(
            share_up_to(x, np.array([place])) - share_up_to(y, np.array([place]))
        )[0] == pytest.approx(gap)


def test_rounding_does_not_choose_the_place():
    # The gap is 0.3 at 1 and at 6, calculated in two ways that differ
    # in the last digit.
    x, y = np.arange(10.0), np.array([0, 0, 0, 0, 5, 5, 6, 7, 8, 9.0])
    assert largest_gap(x, y)[1] == 0.0 and largest_gap(x, y)[0] == pytest.approx(0.3)


def test_many_values_are_quick():
    rng = np.random.default_rng(2)
    x, at = rng.normal(size=200_000), rng.normal(size=200_000)
    start = time.thread_time()
    share_up_to(x, at)
    largest_gap(x, at)
    assert time.thread_time() - start < 1.5
