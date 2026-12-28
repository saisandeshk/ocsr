import math

import numpy as np

from _load import load_solution

diagnose = load_solution(__file__).diagnose
FLAT = np.full(8, 0.5)


def test_a_flat_curve_is_finished():
    assert diagnose(np.full(8, 0.4), FLAT, 10) == "finished"


def test_numbers_that_are_not_finite_break_the_run():
    for bad in (np.nan, np.inf):
        x = FLAT.copy()
        x[3] = bad
        assert diagnose(x, FLAT, 10) == "broken" and diagnose(FLAT, x, 10) == "broken"


def test_far_above_guessing_is_broken():
    train = np.array([2.3, 9.0, 20.0, 3.5])
    assert diagnose(train, np.full(4, 0.5), 10) == "broken"
    assert diagnose(train, np.full(4, 0.5), 100) == "finished"


def test_a_peak_that_is_over_does_not_break_it():
    assert diagnose(np.array([2.3, 30.0, 1.0, 0.4]), np.full(4, 0.5), 10) == "finished"


def test_the_loss_of_guessing_means_dead():
    for classes in (2, 10, 1000):
        train = np.full(8, 1.015 * math.log(classes))
        assert diagnose(train, train + 0.1, classes) == "dead"
        train = np.full(8, 0.97 * math.log(classes))
        assert diagnose(train, train, classes) == "finished"


def test_a_rise_after_the_best_epoch_is_overfitting():
    train = np.linspace(1, 0.1, 8)
    assert (
        diagnose(train, np.array([1.0, 0.8, 0.6, 0.5, 0.5, 0.52, 0.54, 0.56]), 10)
        == "overfitting"
    )
    assert (
        diagnose(train, np.array([1.0, 0.8, 0.6, 0.5, 0.5, 0.52, 0.54, 0.545]), 10)
        == "finished"
    )


def test_only_the_last_epoch_counts_for_overfitting():
    val = np.array([0.5, 0.9, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5])
    assert diagnose(FLAT, val, 10) == "finished"


def test_a_curve_that_still_falls_wants_more_time():
    val = np.array([9.0, 9.0, 9.0, 9.0, 1.0, 1.0, 0.97, 0.97])
    assert diagnose(FLAT, val, 10) == "still learning"
    val = np.array([9.0, 9.0, 9.0, 9.0, 1.0, 1.0, 0.985, 0.985])
    assert diagnose(FLAT, val, 10) == "finished"


def test_the_quarters_are_rounded_down():
    # Seven values: a quarter is one value.
    val = np.array([1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.97])
    assert diagnose(np.full(7, 0.4), val, 10) == "still learning"
