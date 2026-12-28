import numpy as np
import pytest

from _load import load_solution

box = load_solution(__file__).box


def test_quartiles_of_nine_values():
    b = box(np.arange(1.0, 10.0))
    assert (b["q1"], b["median"], b["q3"], b["low"], b["high"]) == (
        3,
        5,
        7,
        1,
        9,
    ) and len(b["outliers"]) == 0


def test_whiskers_end_at_values_and_not_at_the_limit():
    # The box goes from 2 to 4, so the limits are -1 and 7.
    b = box(np.array([1.0, 2.0, 3.0, 4.0, 30.0]))
    assert (b["q1"], b["q3"], b["low"], b["high"]) == (2, 4, 1, 4) and b[
        "outliers"
    ].tolist() == [30]


def test_a_value_on_the_limit_is_no_outlier():
    b = box(np.array([1.0, 2.0, 3.0, 4.0, 7.0]))
    assert b["high"] == 7 and len(b["outliers"]) == 0
    b = box(np.array([-1.0, 2.0, 3.0, 4.0, 5.0]))
    assert b["low"] == -1 and len(b["outliers"]) == 0


def test_outliers_on_both_sides_are_sorted():
    x = np.r_[50.0, np.arange(1.0, 10.0), -40.0, 60.0, -30.0]
    b = box(x)
    assert b["outliers"].tolist() == [-40, -30, 50, 60] and (b["low"], b["high"]) == (
        1,
        9,
    )


def test_the_order_does_not_matter():
    x = np.random.default_rng(1).normal(size=60)
    a, b = box(x), box(np.sort(x)[::-1])
    assert all(np.array_equal(a[k], b[k]) for k in a)


def test_one_value_is_its_own_box():
    b = box(np.array([4.0]))
    assert [b[k] for k in ("q1", "median", "q3", "low", "high")] == [4] * 5 and len(
        b["outliers"]
    ) == 0


def test_values_that_are_all_equal_but_one():
    b = box(np.array([5.0] * 9 + [5.1]))
    assert (b["low"], b["high"]) == (5, 5) and b["outliers"].tolist() == [5.1]


def test_a_bell_has_seven_in_a_thousand():
    x = np.random.default_rng(2).normal(size=200_000)
    assert len(box(x)["outliers"]) / len(x) == pytest.approx(0.007, abs=0.001)
