import math

import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
paired, apart = mod.paired_t_statistic, mod.apart_t_statistic


def test_a_case_by_hand():
    # Differences 1, 2, 3: mean 2, s = 1. Variances of a and b: 1 and 0.
    a, b = np.array([1.0, 2.0, 3.0]), np.array([0.0, 0.0, 0.0])
    assert math.isclose(paired(a, b), 2 * math.sqrt(3)) and math.isclose(
        apart(a, b), 2 * math.sqrt(3)
    )


def test_two_scores_are_enough():
    # Differences 1 and 3: mean 2, variance 2, so the standard error is 1.
    a, b = np.array([1.0, 3.0]), np.zeros(2)
    assert math.isclose(paired(a, b), 2) and math.isclose(apart(a, b), 2)


def test_only_the_differences_count_in_pairs():
    folds = np.array([0.1, 5.0, -3.0, 2.0])
    lead = np.array([0.2, 0.1, 0.3, 0.2])
    assert math.isclose(
        paired(folds + lead, folds), paired(lead, np.zeros(4)), rel_tol=1e-9
    )


def test_folds_that_differ_hide_the_lead_without_pairs():
    folds = np.array([0.1, 5.0, -3.0, 2.0])
    lead = np.array([0.2, 0.1, 0.3, 0.2])
    assert paired(folds + lead, folds) > 4 and 0 < apart(folds + lead, folds) < 0.1


def test_the_other_way_round_changes_the_sign():
    a, b = np.array([0.7, 0.8, 0.6]), np.array([0.6, 0.9, 0.4])
    assert math.isclose(paired(a, b), -paired(b, a)) and math.isclose(
        apart(a, b), -apart(b, a)
    )


def test_the_formulas_on_random_scores():
    rng = np.random.default_rng(0)
    a, b = rng.normal(size=(2, 12))
    d = [x - y for x, y in zip(a, b)]
    mean = sum(d) / 12
    s = math.sqrt(sum((x - mean) ** 2 for x in d) / 11)
    assert math.isclose(paired(a, b), mean / (s / math.sqrt(12)))
    both = sum((a - a.mean()) ** 2) / 11 + sum((b - b.mean()) ** 2) / 11
    assert math.isclose(apart(a, b), mean / math.sqrt(both / 12))


def test_scores_without_a_common_cause_gain_nothing():
    rng = np.random.default_rng(3)
    a, b = rng.normal(1, 1, 4000), rng.normal(0, 1, 4000)
    assert abs(paired(a, b) / apart(a, b) - 1) < 0.05


def test_too_few_or_unequal_scores_are_refused():
    for f in (paired, apart):
        with pytest.raises(ValueError):
            f(np.array([0.5]), np.array([0.4]))
        with pytest.raises(ValueError):
            f(np.array([0.5, 0.6, 0.7]), np.array([0.4, 0.5]))


def test_a_lead_without_any_scatter_is_refused():
    with pytest.raises(ValueError):
        paired(np.array([1.5, 2.5, 3.5]), np.array([1.0, 2.0, 3.0]))
    with pytest.raises(ValueError):
        apart(np.array([1.0, 1.0]), np.array([0.5, 0.5]))
