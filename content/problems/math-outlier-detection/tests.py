import numpy as np

from _load import load_solution

_module = load_solution(__file__)
detect_outliers_zscore = _module.detect_outliers_zscore
detect_outliers_iqr = _module.detect_outliers_iqr

AGES = np.array([31.0, 25, 47, 38, 52, 29, 41, 35, 44, 480])


def test_quartiles_find_the_wrong_age():
    assert np.flatnonzero(detect_outliers_iqr(AGES)).tolist() == [9]


def test_three_standard_deviations_do_not():
    assert not detect_outliers_zscore(AGES).any()


def test_no_value_among_ten_can_be_found_by_the_rule_of_three():
    for far in (1e2, 1e3, 1e4):
        x = np.append(np.arange(9.0), far)
        assert not detect_outliers_zscore(x).any() and detect_outliers_iqr(x).sum() == 1


def test_among_many_values_both_find_it():
    x = np.append(np.random.default_rng(0).normal(size=1000), [9.0, -9.0])
    for detect in (detect_outliers_zscore, detect_outliers_iqr):
        mask = detect(x)
        assert mask.dtype == bool and mask.shape == x.shape and mask[-2:].all()


def test_the_limits_of_the_quartiles_by_hand():
    # The quartiles are 2 and 4, so the limits are -1 and 7.
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert not detect_outliers_iqr(x).any()
    assert detect_outliers_iqr(x, k=0.4).tolist() == [True, False, False, False, True]


def test_a_value_at_the_limit_is_not_marked():
    # The mean is 0 and the standard deviation 1.
    x = np.array([-1.0, 1.0, -1.0, 1.0])
    assert (
        not detect_outliers_zscore(x, threshold=1.0).any()
        and detect_outliers_zscore(x, threshold=0.99).all()
    )


def test_low_values_count_as_well():
    x = np.append(np.arange(20.0), -500.0)
    assert np.flatnonzero(detect_outliers_iqr(x)).tolist() == [20]
    assert np.flatnonzero(detect_outliers_zscore(x)).tolist() == [20]


def test_values_that_are_all_equal():
    with np.errstate(all="raise"):
        for detect in (detect_outliers_zscore, detect_outliers_iqr):
            assert not detect(np.full(5, 3.0)).any()


def test_the_values_are_left_as_they_were():
    x = AGES.copy()
    detect_outliers_iqr(x), detect_outliers_zscore(x)
    assert np.array_equal(x, AGES)
