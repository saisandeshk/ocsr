import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
split_error, explained_variance = mod.split_error, mod.explained_variance


import numpy as np
import pytest

Y = np.array([1.0, 2.0, 3.0, 6.0])


def test_a_shift_alone():
    got = split_error(Y, Y - 3)
    assert got == pytest.approx((9, 0, 0)) and [type(v) for v in got] == [float] * 3
    assert (
        explained_variance(Y, Y - 3) == pytest.approx(1)
        and type(explained_variance(Y, Y)) is float
    )


def test_a_stretch_around_the_mean():
    # The variance of Y is 3.5.
    # Twice the distance from the mean is an error of one standard deviation.
    assert split_error(Y, 3 + 2 * (Y - 3)) == pytest.approx((0, 3.5, 0))
    assert explained_variance(Y, 3 + 2 * (Y - 3)) == pytest.approx(0)


def test_errors_that_have_nothing_to_do_with_the_truth():
    y = np.array([0.0, 0.0, 4.0, 4.0])
    p = np.array([1.0, -1.0, 5.0, 3.0])
    shift, stretch, scatter = split_error(y, p)
    # r ** 2 is 4 / 5, so a fifth of the variance 4 is scatter.
    # The predictions scatter a little too much.
    assert (shift, scatter) == pytest.approx((0, 0.8)) and stretch == pytest.approx(
        (np.sqrt(5) - 4 / np.sqrt(5)) ** 2
    )


def test_the_parts_add_up_to_the_squared_error():
    rng = np.random.default_rng(0)
    for _ in range(20):
        y, p = rng.normal(2, 3, size=15), rng.normal(-1, 2, size=15)
        p = p + rng.uniform(-2, 2) * y
        parts = split_error(y, p)
        assert sum(parts) == pytest.approx(np.mean((y - p) ** 2)) and min(parts) >= 0


def test_the_scatter_is_what_no_line_can_repair():
    rng = np.random.default_rng(1)
    y = rng.normal(size=40)
    p = 7 - 0.3 * y + rng.normal(size=40)
    b, a = np.polyfit(p, y, 1)
    assert split_error(y, p)[2] == pytest.approx(np.mean((a + b * p - y) ** 2))
    repaired = split_error(y, a + b * p)
    assert repaired[:2] == pytest.approx((0, 0), abs=1e-12)


def test_the_same_prediction_for_all():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert split_error(Y, np.full(4, 5.0)) == pytest.approx((4, 0, 3.5))
    assert explained_variance(Y, np.full(4, 5.0)) == pytest.approx(0)


def test_the_difference_to_r_squared_is_the_shift():
    rng = np.random.default_rng(2)
    y = rng.normal(size=30)
    p = 0.7 * y + 1.5 + 0.2 * rng.normal(size=30)
    r2 = 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    assert explained_variance(y, p) - r2 == pytest.approx(
        split_error(y, p)[0] / y.var()
    )


def test_it_agrees_with_scikit_learn():
    metrics = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(3)
    y, p = rng.normal(size=(2, 50))
    assert explained_variance(y, p + y) == pytest.approx(
        metrics.explained_variance_score(y, p + y)
    )


def test_the_arrays_stay_as_they_are():
    y, p = Y.copy(), 2 * Y
    split_error(y, p)
    explained_variance(y, p)
    assert np.array_equal(y, Y) and np.array_equal(p, 2 * Y)
