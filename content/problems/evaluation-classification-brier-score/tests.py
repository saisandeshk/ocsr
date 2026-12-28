import numpy as np
import pytest
from _load import load_solution

brier_score = load_solution(__file__).brier_score


def test_the_squares_by_hand():
    # (0.1^2 + 0.3^2 + 0.6^2) / 3
    assert np.isclose(
        brier_score(np.array([1, 0, 1]), np.array([0.9, 0.3, 0.4])), 0.46 / 3
    )


def test_always_one_half_gets_a_quarter():
    assert np.isclose(brier_score(np.array([0, 1, 1, 0]), np.full(4, 0.5)), 0.25)


def test_sure_and_right_and_sure_and_wrong():
    y = np.array([1, 0, 1])
    assert brier_score(y, y * 1.0) == 0.0
    assert brier_score(y, 1.0 - y) == 1.0


def test_the_honest_forecast_is_the_best_one():
    for rainy in (1, 4, 7, 10):
        y = np.array([1] * rainy + [0] * (10 - rainy))
        ps = np.linspace(0, 1, 101)
        assert np.isclose(
            ps[np.argmin([brier_score(y, np.full(10, p)) for p in ps])], rainy / 10
        )


def test_a_label_that_is_no_label_is_an_error():
    for labels in ([1, -1], [2, 0], [0.5, 1]):
        with pytest.raises(ValueError):
            brier_score(np.array(labels), np.array([0.5, 0.5]))


def test_a_number_that_is_no_probability_is_an_error():
    for p in (-0.1, 1.2, np.nan):
        with pytest.raises(ValueError):
            brier_score(np.array([1, 0]), np.array([p, 0.5]))


def test_lengths_that_differ_and_no_examples_are_errors():
    with pytest.raises(ValueError):
        brier_score(np.array([1, 0]), np.array([0.5]))
    with pytest.raises(ValueError):
        brier_score(np.array([]), np.array([]))


def test_the_result_is_a_float_and_nothing_is_changed():
    y, p = np.array([1, 0]), np.array([0.8, 0.1])
    assert type(brier_score(y, p)) is float
    assert np.array_equal(y, [1, 0]) and np.array_equal(p, [0.8, 0.1])
