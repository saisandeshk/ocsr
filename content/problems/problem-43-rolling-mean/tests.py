import time

import numpy as np

from _load import load_solution

past_mean = load_solution(__file__).past_mean


def slow(y, w):
    return np.array(
        [np.mean(y[t - w : t]) if t >= w else np.nan for t in range(len(y))],
        dtype=float,
    )


def test_a_window_of_one_is_the_value_before():
    assert np.array_equal(
        past_mean(np.array([3.0, 1.0, 2.0]), 1), [np.nan, 3, 1], equal_nan=True
    )


def test_the_present_value_is_not_in_its_mean():
    y = np.array([1.0, 1.0, 1.0, 50.0, 1.0])
    assert np.allclose(past_mean(y, 3)[3:], [1, 52 / 3])


def test_without_enough_past_there_is_no_mean():
    assert np.isnan(past_mean(np.arange(9.0), 4)).tolist() == [True] * 4 + [False] * 5


def test_a_window_as_long_as_the_series_or_longer():
    for w in (5, 6, 50):
        got = past_mean(np.arange(5.0), w)
        assert got.shape == (5,) and np.isnan(got).all()
    assert past_mean(np.array([]), 3).shape == (0,)


def test_it_agrees_with_adding_up_each_window():
    y = np.random.default_rng(0).normal(5, 3, 200)
    for w in (1, 2, 7, 30, 199):
        assert np.allclose(past_mean(y, w), slow(y, w), equal_nan=True)


def test_later_values_change_nothing_before_them():
    y = np.random.default_rng(1).normal(size=50)
    other = y.copy()
    other[30:] += 1000
    assert np.allclose(past_mean(y, 7)[:31], past_mean(other, 7)[:31], equal_nan=True)


def test_a_long_window_costs_no_more_than_a_short_one():
    y = np.random.default_rng(2).normal(size=400_000)
    began = time.thread_time()
    past_mean(y, 100_000)
    assert time.thread_time() - began < 1


def test_integers_give_floats_and_stay_as_they_are():
    y = np.array([1, 2, 4])
    got = past_mean(y, 2)
    assert got.dtype == float and got[2] == 1.5 and y.tolist() == [1, 2, 4]
