import math

import numpy as np
import pytest

from _load import load_solution

mean_interval = load_solution(__file__).mean_interval


def test_two_values_by_hand():
    # Mean 1, s = sqrt(2), standard error 1, and the factor for one degree
    # of freedom is 12.706.
    low, high = mean_interval(np.array([0.0, 2.0]))
    assert math.isclose(low, 1 - 12.7062, rel_tol=1e-4) and math.isclose(
        high, 1 + 12.7062, rel_tol=1e-4
    )


def test_five_values_by_hand():
    x = np.array([2.0, 4.0, 6.0, 8.0, 10.0])
    low, high = mean_interval(x)
    assert math.isclose(low, 6 - 2.776445 * math.sqrt(10 / 5), rel_tol=1e-5)
    assert math.isclose(high, 6 + 2.776445 * math.sqrt(10 / 5), rel_tol=1e-5)


def test_the_mean_is_in_the_middle():
    x = np.array([3.0, 7.0, 7.5, 1.0])
    low, high = mean_interval(x, 0.8)
    assert math.isclose((low + high) / 2, x.mean())


def test_more_confidence_makes_it_wider():
    x = np.array([3.0, 7.0, 7.5, 1.0])
    widths = [
        high - low
        for low, high in (mean_interval(x, c) for c in (0.5, 0.8, 0.95, 0.99))
    ]
    assert widths == sorted(widths) and widths[0] < widths[-1] / 5


def test_values_that_agree_leave_no_room():
    low, high = mean_interval(np.full(6, 0.75))
    assert math.isclose(low, 0.75) and math.isclose(high, 0.75)


def test_it_holds_the_truth_as_often_as_it_says():
    rng = np.random.default_rng(0)
    for confidence in (0.8, 0.95):
        ends = [mean_interval(x, confidence) for x in rng.normal(3, 2, size=(600, 5))]
        assert (
            abs(np.mean([low <= 3 <= high for low, high in ends]) - confidence) < 0.04
        )


def test_one_value_is_refused():
    for x in (np.array([]), np.array([5.0])):
        with pytest.raises(ValueError):
            mean_interval(x)
