import numpy as np
import pytest
from scipy import stats

from _load import load_solution

mod = load_solution(__file__)
skewness, predict = mod.skewness, mod.predict


def test_symmetric_values_have_no_skewness():
    assert skewness(np.array([1.0, 2.0, 3.0])) == pytest.approx(0) and skewness(
        np.array([-5.0, 0.0, 0.0, 5.0])
    ) == pytest.approx(0)


def test_the_tail_decides_on_the_sign():
    x = np.array([1.0, 1.0, 1.0, 2.0, 9.0])
    assert skewness(x) > 1 and skewness(-x) == pytest.approx(-skewness(x))


def test_the_skewness_agrees_with_scipy():
    x = np.random.default_rng(1).gamma(2, size=500)
    assert skewness(x) == pytest.approx(stats.skew(x)) and skewness(
        3 * x + 7
    ) == pytest.approx(skewness(x))


def test_a_perfect_model_needs_no_correction():
    y = np.array([1.0, 10.0, 100.0])
    assert predict(np.log([5.0, 7.0]), np.log(y), y) == pytest.approx([5, 7])


def test_the_factor_is_the_mean_of_the_turned_back_residuals():
    # The logarithms 0 and 2 with the prediction 1 for both.
    y = np.exp([0.0, 2.0])
    want = np.e * (np.exp(-1) + np.exp(1)) / 2
    assert (
        predict(np.array([1.0]), np.array([1.0, 1.0]), y)
        == pytest.approx([want])
        == [y.mean()]
    )


def test_the_sum_is_right_afterwards():
    rng = np.random.default_rng(2)
    x = rng.uniform(0, 2, 50_000)
    y = np.exp(1 + x + rng.normal(0, 0.9, len(x)))
    z = 1 + x
    assert np.exp(z).sum() / y.sum() < 0.75 and predict(
        z, z, y
    ).sum() / y.sum() == pytest.approx(1, abs=0.02)


def test_a_model_that_is_always_too_low_is_corrected_as_well():
    y = np.array([4.0, 8.0])
    assert predict(np.log([2.0, 4.0]), np.log([2.0, 4.0]), y) == pytest.approx([4, 8])


def test_new_and_old_data_can_have_different_lengths():
    assert predict(
        np.zeros(5), np.zeros(3), np.array([1.0, 2.0, 3.0])
    ) == pytest.approx([2] * 5)
