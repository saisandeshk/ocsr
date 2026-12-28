import math
import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
alarm_day, false_alarms = mod.alarm_day, mod.false_alarms


def rows(*buyers, visitors=100):
    """One row per day, with this many buyers among the visitors."""
    return np.array([[1] * b + [0] * (visitors - b) for b in buyers])


def test_the_first_day_beyond_the_limit_is_named():
    # Day 0: 20 % and 20 %. Day 1: 20 % and 35 % of 200, z = 3.36.
    assert alarm_day(rows(20, 20), rows(20, 50), 1.96) == 1


def test_all_visitors_so_far_count_and_not_only_todays():
    # Day 1 alone would give z = 2.0; with day 0, it is less.
    old, new = rows(20, 20), rows(20, 32)
    alone = 0.12 / math.sqrt(2 * 0.26 * 0.74 / 100)
    assert alone > 1.9 and alarm_day(old, new, 1.9) is None
    assert alarm_day(old[1:], new[1:], 1.9) == 0


def test_a_loss_and_a_gain_both_count():
    assert (
        alarm_day(rows(20), rows(40), 1.96) == alarm_day(rows(40), rows(20), 1.96) == 0
    )


def test_the_z_value_by_hand():
    z = 0.1 / math.sqrt(2 * 0.25 * 0.75 / 100)
    assert (
        alarm_day(rows(20), rows(30), z - 0.001) == 0
        and alarm_day(rows(20), rows(30), z + 0.001) is None
    )


def test_days_without_any_buyer_are_no_alarm():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert alarm_day(rows(0, 0), rows(0, 0), 1.96) is None
        assert alarm_day(rows(100), rows(100), 1.96) is None
        assert alarm_day(rows(0, 5), rows(0, 60), 1.96) == 1


def test_one_look_is_wrong_once_in_twenty():
    assert (
        abs(false_alarms(1, 400, 0.3, 1.96, 3000, np.random.default_rng(0)) - 0.05)
        < 0.015
    )


def test_more_looks_mean_more_false_alarms():
    got = [
        false_alarms(days, 60, 0.3, 1.96, 1000, np.random.default_rng(1))
        for days in (1, 5, 20)
    ]
    assert got[0] < got[1] < got[2] and got[2] > 0.17


def test_the_draws_come_in_the_given_order():
    rng, twin = np.random.default_rng(5), np.random.default_rng(5)
    got = false_alarms(4, 30, 0.4, 1.0, 40, rng)
    want = 0
    for _ in range(40):
        old, new = ((twin.random((4, 30)) < 0.4).astype(int) for _ in range(2))
        want += alarm_day(old, new, 1.0) is not None
    assert got == want / 40 and rng.random() == twin.random()
