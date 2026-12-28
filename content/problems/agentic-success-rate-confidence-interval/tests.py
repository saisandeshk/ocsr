import math

from _load import load_solution

_module = load_solution(__file__)
success_rate, wilson_interval = _module.success_rate, _module.wilson_interval
runs_needed = _module.runs_needed


def test_the_rate_by_hand():
    assert (
        success_rate(3, 4) == 0.75
        and success_rate(0, 5) == 0
        and success_rate(0, 0) == 0
    )


def test_an_interval_by_hand():
    # z = 2, 2 of 4: the center is (1/2 + 1/2) / 2 = 1/2,
    # half the width 2 * sqrt(1/16 + 1/16) / 2.
    low, high = wilson_interval(2, 4, z=2)
    assert math.isclose(low, 0.5 - math.sqrt(1 / 8)) and math.isclose(
        high, 0.5 + math.sqrt(1 / 8)
    )


def test_an_interval_from_a_table():
    # 8 of 10 at 95%, as statsmodels and others give it: 0.4902 to 0.9433.
    low, high = wilson_interval(8, 10)
    assert math.isclose(low, 0.4902, abs_tol=1e-4) and math.isclose(
        high, 0.9433, abs_tol=1e-4
    )


def test_the_ends_are_exactly_z_deviations_away():
    for successes, n in ((1, 7), (5, 9), (30, 40)):
        for p in wilson_interval(successes, n, z=1.5):
            assert math.isclose(
                abs(successes / n - p), 1.5 * math.sqrt(p * (1 - p) / n)
            )


def test_no_failures_do_not_prove_perfection():
    low, high = wilson_interval(10, 10)
    assert 0.7 < low < 0.75 and math.isclose(high, 1)
    low, high = wilson_interval(0, 10)
    assert math.isclose(low, 0, abs_tol=1e-12) and 0.25 < high < 0.3


def test_the_ends_never_leave_the_range():
    for n in range(1, 200):
        for z in (0.5, 1.96, 3.0):
            assert wilson_interval(n, n, z)[1] <= 1 and wilson_interval(0, n, z)[0] >= 0


def test_no_runs_leave_everything_open():
    assert wilson_interval(0, 0) == (0, 1)


def test_success_and_failure_are_mirrored():
    low, high = wilson_interval(3, 11)
    other_low, other_high = wilson_interval(8, 11)
    assert math.isclose(low, 1 - other_high) and math.isclose(high, 1 - other_low)


def test_a_larger_z_is_more_careful():
    low, high = wilson_interval(6, 10, z=1.0)
    wide_low, wide_high = wilson_interval(6, 10, z=2.58)
    assert wide_low < low < 0.6 < high < wide_high


def test_the_number_of_runs_by_hand():
    # z = 2 and a width of 1/2: (2 / 0.5)^2 - 4 = 12.
    # With 12 runs and 6 successes the interval is 1/4 to 3/4.
    assert runs_needed(0.5, z=2) == 12
    assert math.isclose(wilson_interval(6, 12, z=2)[0], 0.25)
    assert isinstance(runs_needed(0.3), int)


def test_one_run_less_is_not_enough():
    for z in (1.1, 1.96, 2.58):
        for width in (0.33, 0.1, 0.07, 0.013):
            n = runs_needed(width, z)

            def reached(n):
                low, high = wilson_interval(n / 2, n, z)
                return high - low

            assert reached(n) <= width < reached(n - 1)


def test_the_whole_range_needs_no_runs():
    assert runs_needed(1.0) == 0 and runs_needed(1.7) == 0
