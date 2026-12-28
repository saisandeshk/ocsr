import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
last_index, as_of = mod.last_index, mod.as_of
nan = np.nan


def same(got, want):
    return np.array_equal(
        np.asarray(got, float), np.asarray(want, float), equal_nan=True
    )


def test_the_last_entry_before_each_moment():
    assert last_index(
        np.array([10, 20, 30]), np.array([25, 35, 11, 29.9])
    ).tolist() == [1, 2, 0, 1]


def test_a_value_is_known_at_its_own_moment():
    assert last_index(np.array([10, 20, 30]), np.array([10, 20, 30])).tolist() == [
        0,
        1,
        2,
    ]


def test_of_equal_times_the_last_one_counts():
    assert last_index(np.array([1, 5, 5, 5, 9]), np.array([5, 6])).tolist() == [3, 3]
    assert same(as_of(np.array([5, 5]), np.array([1.0, 2.0]), np.array([5]), 10), [2])


def test_before_the_first_entry_nothing_is_known():
    assert last_index(np.array([10, 20]), np.array([9.99, -5])).tolist() == [-1, -1]
    # The last value of all must not turn up here, not even if the age allows it.
    assert same(
        as_of(np.array([10, 20]), np.array([7.0, 8.0]), np.array([9, 10]), 1e9),
        [nan, 7],
    )


def test_old_values_are_not_used():
    got = as_of(
        np.array([0.0, 100.0]),
        np.array([1.0, 2.0]),
        np.array([30, 30.5, 99, 130, 131]),
        30,
    )
    assert same(got, [1, nan, nan, 2, nan])


def test_whole_numbers_come_back_as_floats():
    got = as_of(np.array([1, 2]), np.array([3, 4]), np.array([0, 2]), 5)
    assert got.dtype.kind == "f" and same(got, [nan, 4])


def test_nothing_comes_from_the_future():
    rng = np.random.default_rng(1)
    times = np.sort(rng.uniform(0, 100, 60)).round(1)
    moments = rng.uniform(-5, 110, 400).round(1)
    # Each value is the time at which it became known.
    got = as_of(times, times, moments, 3.0)
    known = ~np.isnan(got)
    assert (got[known] <= moments[known]).all() and (
        moments[known] - got[known] <= 3.0 + 1e-9
    ).all()
    for m, g in zip(moments, got):
        earlier = [t for t in times if t <= m and m - t <= 3.0]
        assert (np.isnan(g) and not earlier) or g == max(earlier)


def test_a_million_moments_are_quick():
    rng = np.random.default_rng(2)
    times, moments = np.sort(rng.random(1_000_000)), rng.random(1_000_000)
    start = time.thread_time()
    as_of(times, times, moments, 1.0)
    assert time.thread_time() - start < 2
