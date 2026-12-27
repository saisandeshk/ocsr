import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
test = mod.two_proportion_test
# The name begins with "test", and pytest should not run it.
test.__test__ = False


def test_the_difference_is_new_minus_old():
    assert math.isclose(test(10, 100, 30, 200)[0], 0.05)
    assert math.isclose(test(30, 200, 10, 100)[0], -0.05)


def test_equal_rates_are_no_evidence():
    difference, p, (low, high) = test(30, 300, 10, 100)
    assert math.isclose(difference, 0, abs_tol=1e-12) and math.isclose(p, 1)
    assert math.isclose(low, -high) and high > 0


def test_the_p_value_takes_the_common_rate():
    # 20 of 200 against 90 of 600: common rate 110 / 800, by hand.
    se = math.sqrt(0.1375 * 0.8625 * (1 / 200 + 1 / 600))
    want = math.erfc(0.05 / se / math.sqrt(2))
    assert math.isclose(test(20, 200, 90, 600)[1], want, rel_tol=1e-6)


def test_the_interval_takes_both_rates():
    se = math.sqrt(0.1 * 0.9 / 200 + 0.15 * 0.85 / 600)
    low, high = test(20, 200, 90, 600)[2]
    assert math.isclose(low, 0.05 - 1.959964 * se, rel_tol=1e-5)
    assert math.isclose(high, 0.05 + 1.959964 * se, rel_tol=1e-5)


def test_the_direction_does_not_change_the_p_value():
    assert math.isclose(test(18, 200, 30, 250)[1], test(30, 250, 18, 200)[1])


def test_nobody_or_everybody_bought():
    assert test(0, 50, 0, 70)[:2] == (0, 1)
    assert test(50, 50, 70, 70)[:2] == (0, 1)


def test_more_visitors_make_the_same_difference_surer():
    p = [test(9 * k, 100 * k, 11 * k, 100 * k)[1] for k in (1, 10, 100)]
    assert p[0] > 0.5 > p[1] > 0.05 > p[2]


def test_a_test_of_two_equal_buttons_is_wrong_once_in_twenty():
    rng = np.random.default_rng(0)
    a, b = rng.binomial(1500, 0.12, 3000), rng.binomial(900, 0.12, 3000)
    alarms = np.mean([test(int(x), 1500, int(y), 900)[1] < 0.05 for x, y in zip(a, b)])
    assert abs(alarms - 0.05) < 0.015


def test_the_interval_holds_the_truth_in_nineteen_of_twenty():
    rng = np.random.default_rng(1)
    a, b = rng.binomial(1500, 0.10, 3000), rng.binomial(900, 0.16, 3000)
    ranges = [test(int(x), 1500, int(y), 900)[2] for x, y in zip(a, b)]
    assert abs(np.mean([low <= 0.06 <= high for low, high in ranges]) - 0.95) < 0.015
