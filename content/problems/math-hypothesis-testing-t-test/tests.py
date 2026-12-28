import math

import numpy as np
import pytest

from _load import load_solution

welch_test = load_solution(__file__).welch_test


def test_a_small_case_by_hand():
    # Means 2 and 6, variances 1 and 4, e = 1/3 and 4/3.
    t, df, p = welch_test(np.array([1.0, 2.0, 3.0]), np.array([4.0, 6.0, 8.0]))
    assert math.isclose(t, -4 / math.sqrt(5 / 3))
    assert math.isclose(df, (5 / 3) ** 2 / ((1 / 9) / 2 + (16 / 9) / 2))
    assert math.isclose(p, 0.0547867660, rel_tol=1e-6)


def test_the_order_of_the_groups_changes_the_sign_only():
    a, b = np.array([1.0, 2.0, 4.0, 3.0]), np.array([2.0, 9.0, 5.0])
    one, two = welch_test(a, b), welch_test(b, a)
    assert (
        math.isclose(one[0], -two[0])
        and math.isclose(one[1], two[1])
        and math.isclose(one[2], two[2])
    )


def test_equal_groups_have_all_degrees_of_freedom():
    a = np.array([1.0, 2.0, 3.0, 4.0])
    t, df, p = welch_test(a, a + 0.0)
    assert t == 0 and math.isclose(df, 6) and math.isclose(p, 1)


def test_a_quiet_group_does_not_add_degrees_of_freedom():
    quiet, wild = np.array([5.0, 5.0, 5.0, 5.0, 5.0, 5.0]), np.array([1.0, 9.0, 4.0])
    assert math.isclose(welch_test(quiet, wild)[1], 2)


def test_it_agrees_with_known_numbers():
    # From scipy.stats.ttest_ind(a, b, equal_var=False).
    a = np.array(
        [
            27.5,
            21.0,
            19.0,
            23.6,
            17.0,
            17.9,
            16.9,
            20.1,
            21.9,
            22.6,
            23.1,
            19.6,
            19.0,
            21.7,
            21.4,
        ]
    )
    b = np.array(
        [
            27.1,
            22.0,
            20.8,
            23.4,
            23.4,
            23.5,
            25.8,
            22.0,
            24.8,
            20.2,
            21.9,
            22.1,
            22.9,
            30.5,
            31.3,
            26.0,
            28.0,
        ]
    )
    t, df, p = welch_test(a, b)
    assert math.isclose(t, -3.3970601937, rel_tol=1e-8)
    assert math.isclose(df, 29.9921530162, rel_tol=1e-8)
    assert math.isclose(p, 0.00193896045, rel_tol=1e-6)


def test_false_alarms_come_once_in_twenty_despite_unequal_scatter():
    rng = np.random.default_rng(0)
    alarms = [
        welch_test(rng.normal(0, 1, 20), rng.normal(0, 6, 6))[2] < 0.05
        for _ in range(1500)
    ]
    assert abs(np.mean(alarms) - 0.05) < 0.02


def test_no_scatter_at_all_is_refused():
    with pytest.raises(ValueError):
        welch_test(np.array([1.0, 1.0]), np.array([2.0, 2.0, 2.0]))
