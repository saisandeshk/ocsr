import numpy as np
import pytest

from _load import load_solution

lag_table = load_solution(__file__).lag_table
N = np.nan


def same(got, want):
    return got.dtype == float and np.array_equal(
        got, np.array(want, dtype=float), equal_nan=True
    )


def test_the_value_before():
    assert same(lag_table(np.array([5.0, 6.0, 7.0]), [1]), [[N], [5], [6]])


def test_several_lags_in_their_order():
    assert same(
        lag_table(np.array([1.0, 2.0, 3.0, 4.0]), [2, 1]),
        [[N, N], [N, 1], [1, 2], [2, 3]],
    )


def test_a_lag_longer_than_the_series_is_all_gaps():
    assert same(lag_table(np.array([1.0, 2.0]), [5, 1, 2]), [[N, N, N], [N, 1, N]])


def test_no_row_sees_its_own_value_or_a_later_one():
    y = np.random.default_rng(0).normal(size=60)
    table = lag_table(y, [1, 7, 24])
    later = y.copy()
    later[40:] += 100
    assert np.array_equal(table[:41], lag_table(later, [1, 7, 24])[:41], equal_nan=True)


def test_a_lag_that_is_not_known_yet_is_refused():
    y = np.arange(50.0)
    with pytest.raises(ValueError):
        lag_table(y, [24, 1], ahead=24)
    assert lag_table(y, [24, 48], ahead=24).shape == (50, 2)


def test_today_and_the_future_are_never_allowed():
    for k in (0, -1):
        with pytest.raises(ValueError):
            lag_table(np.arange(5.0), [k])


def test_a_series_of_integers_gives_floats():
    y = np.array([3, 4, 5])
    assert same(lag_table(y, [1]), [[N], [3], [4]]) and y.tolist() == [3, 4, 5]


def test_no_lags_give_a_table_without_columns():
    assert lag_table(np.arange(4.0), []).shape == (4, 0)
