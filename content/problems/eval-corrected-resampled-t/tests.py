import numpy as np
import pytest
from _load import load_solution

corrected_resampled_t = load_solution(__file__).corrected_resampled_t


def test_three_differences_by_hand():
    # The mean is 2, the variance 1, and 1/3 + 1/9 is 4/9.
    assert np.isclose(corrected_resampled_t(np.array([1.0, 2.0, 3.0]), 9, 1), 3.0)


def test_only_the_ratio_of_the_rows_counts():
    d = np.array([0.1, 0.3, 0.2, -0.1])
    assert np.isclose(
        corrected_resampled_t(d, 90, 10), corrected_resampled_t(d, 900, 100)
    )


def test_a_larger_test_part_makes_it_more_careful():
    d = np.array([1.0, 2.0, 3.0])
    values = [corrected_resampled_t(d, 100 - n, n) for n in (1, 10, 30, 50)]
    assert values == sorted(values, reverse=True)
    assert values[0] < d.mean() / np.sqrt(d.var(ddof=1) / 3)


def test_the_sign_says_which_model_is_ahead():
    d = np.array([1.0, 2.0, 3.0])
    assert np.isclose(corrected_resampled_t(-d, 9, 1), -3.0)


def test_the_unit_does_not_matter():
    d = np.array([0.5, 1.5, 2.5, 1.0])
    assert np.isclose(
        corrected_resampled_t(100 * d, 9, 1), corrected_resampled_t(d, 9, 1)
    )


def test_many_splits_do_not_make_it_as_sure_as_one_likes():
    d = np.tile([0.0, 1.0, 2.0], 2000)
    limit = d.mean() / np.sqrt(1 / 9 * d.var())
    assert limit * 0.99 < corrected_resampled_t(d, 9, 1) < limit


def test_what_cannot_be_answered_is_an_error():
    for d, n_train, n_test in (
        ([1.0], 9, 1),
        ([0.1, 0.1, 0.1], 9, 1),
        ([1.0, 2.0], 0, 1),
        ([1.0, 2.0], 9, 0),
    ):
        with pytest.raises(ValueError):
            corrected_resampled_t(np.array(d), n_train, n_test)


def test_two_equal_models_are_rarely_called_different():
    # Ten splits of the same 100 cases. Which of two coins is better there?
    # The limit for ten values is 2.26.
    rng = np.random.default_rng(0)
    plain = corrected = 0
    for _ in range(400):
        ahead = rng.normal(
            size=100
        )  # how much better one model is on each case, by chance alone
        d = np.array(
            [rng.choice(ahead, size=20, replace=False).mean() for _ in range(10)]
        )
        plain += abs(d.mean() / np.sqrt(d.var(ddof=1) / 10)) > 2.26
        corrected += abs(corrected_resampled_t(d, 80, 20)) > 2.26
    assert plain / 400 > 0.15 and corrected / 400 < 0.08


def test_the_result_is_a_float_and_nothing_is_changed():
    d = np.array([1.0, 2.0])
    assert type(corrected_resampled_t(d, 9, 1)) is float and np.array_equal(
        d, [1.0, 2.0]
    )
