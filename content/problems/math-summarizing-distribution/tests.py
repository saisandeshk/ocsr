import numpy as np

from _load import load_solution

profile = load_solution(__file__).profile


def test_a_small_column_by_hand():
    got = profile(np.array([1.0, 2.0, 2.0, 4.0, 6.0]))
    assert got == {
        "missing": 0,
        "mean": 3.0,
        "median": 2.0,
        "top": 2.0,
        "top_count": 2,
        "far": 0,
    }


def test_gaps_are_counted_and_left_out():
    got = profile(np.array([np.nan, 4.0, np.nan, 8.0, 8.0]))
    assert (got["missing"], got["mean"], got["median"], got["top"]) == (
        2,
        6.7,
        8.0,
        8.0,
    )


def test_of_equally_frequent_values_the_smallest_is_named():
    got = profile(np.array([9.0, 3.0, 9.0, 3.0, 5.0]))
    assert (got["top"], got["top_count"]) == (3.0, 2)


def test_only_values_beyond_three_ranges_count():
    # The quartiles are 1 and 5, so the limits are -11 and 17: only the 99 is far out.
    x = np.concatenate([np.tile(np.arange(7.0), 100), [-4.0, -4.5, 10.0, 10.5, 99.0]])
    assert np.quantile(x, [0.25, 0.75]).tolist() == [1, 5]
    assert profile(x)["far"] == 1


def test_values_far_out_are_counted_on_both_sides():
    ends = [3.0, 4.0, 4.5, 17.5, 18.0, 19.0]
    x = np.concatenate([np.repeat([10.0, 11.0, 12.0], 200), ends])
    # Quartiles 10 and 12: the limits are 4 and 18, and count as near.
    assert profile(x)["far"] == 2


def test_a_huge_value_moves_the_mean_and_not_the_median():
    x = np.arange(101.0)
    y = x.copy()
    y[-1] = 1e6
    a, b = profile(x), profile(y)
    assert a["median"] == b["median"] == 50.0 and b["mean"] > 9000 and b["far"] == 1


def test_the_types_are_plain_python():
    got = profile(np.array([1.0, np.nan]))
    assert [type(v) for v in got.values()] == [int, float, float, float, int, int]
    assert list(got) == ["missing", "mean", "median", "top", "top_count", "far"]


def test_the_column_is_not_changed():
    x = np.array([3.0, np.nan, 1.0])
    profile(x)
    assert x[0] == 3 and np.isnan(x[1]) and x[2] == 1
