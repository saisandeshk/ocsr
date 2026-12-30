import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
mape, best_constant = mod.mape, mod.best_constant


def test_the_error_in_percent_of_the_truth():
    got = mape(np.array([10.0, 200.0]), np.array([15.0, 190.0]))
    assert got == pytest.approx((50 + 5) / 2) and type(got) is float


def test_too_low_ends_at_a_hundred_and_too_high_does_not():
    y = np.array([4.0, 5.0])
    assert mape(y, np.zeros(2)) == pytest.approx(100) and mape(
        y, 11 * y
    ) == pytest.approx(1000)


def test_the_truth_is_in_the_denominator():
    a, b = np.array([1.0]), np.array([2.0])
    assert mape(a, b) == pytest.approx(100) and mape(b, a) == pytest.approx(50)


def test_a_percentage_of_nothing_is_refused():
    for y in (np.array([1.0, 0.0]), np.array([3.0, -2.0])):
        with pytest.raises(ValueError):
            mape(y, np.ones(2))
        with pytest.raises(ValueError):
            best_constant(y)
    with pytest.raises(ValueError):
        mape(np.ones(3), np.ones((3, 1)))


def test_one_small_day_outweighs_four_large_ones():
    assert best_constant(np.array([10.0, 13.0, 2.0, 11.0, 12.0])) == 2.0


def test_the_half_is_reached_by_the_first_value():
    # Weights 1/2, 1/4 and 1/4: the first one is exactly half.
    got = best_constant(np.array([4.0, 2.0, 4.0]))
    assert got == 2.0 and type(got) is float
    assert best_constant(np.array([3.0, 3.0, 3.0])) == 3.0
    assert best_constant(np.array([5.0, 6.0, 7.0])) == 6.0
    # The weights are tiny here, and so is what counts as equal.
    assert best_constant(np.array([5e13, 6e13, 7e13])) == 6e13


def test_no_other_number_is_better():
    rng = np.random.default_rng(0)
    for _ in range(30):
        y = rng.lognormal(1, 1, size=rng.integers(1, 12))
        best = mape(y, np.full(len(y), best_constant(y)))
        assert all(
            mape(y, np.full(len(y), c)) >= best - 1e-9
            for c in np.linspace(0, y.max() * 1.1, 400)
        )


def test_it_lies_below_the_median_for_skewed_sales():
    y = np.random.default_rng(1).lognormal(2, 1, size=2001)
    # For this distribution, the weighted median is the median divided by e.
    assert best_constant(y) == pytest.approx(np.exp(1), rel=0.1) and np.median(
        y
    ) == pytest.approx(np.exp(2), rel=0.1)


def test_the_sales_stay_in_their_order():
    y = np.array([3.0, 1.0, 2.0])
    best_constant(y)
    mape(y, y)
    assert y.tolist() == [3, 1, 2]
