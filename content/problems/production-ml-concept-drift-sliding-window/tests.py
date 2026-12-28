import numpy as np

from _load import load_solution

cusum = load_solution(__file__).cusum


def test_a_steady_excess_adds_up():
    # Each day adds 1.5 - 0.5 = 1, so the sum is 6 on day 5.
    assert cusum(np.full(20, 1.5), mean=0, std=1) == (5, 0)


def test_the_limit_itself_is_no_alarm():
    assert cusum(np.full(5, 1.5), mean=0, std=1) == (None, None)
    assert cusum(np.full(5, 1.5), mean=0, std=1, h=4.99) == (4, 0)


def test_the_values_are_measured_in_standard_deviations():
    assert cusum(100 + 3 * np.full(20, 1.5), mean=100, std=3) == (5, 0)


def test_quiet_days_do_not_build_up_a_credit():
    values = np.concatenate([np.full(50, -4.0), np.full(20, 1.5)])
    assert cusum(values, mean=0, std=1) == (55, 50)


def test_the_climb_begins_after_the_last_zero():
    # Sums: 1, 2, 0, 0, 1, 2, ...
    values = np.array([1.5, 1.5, -3.0, 0.0, *[1.5] * 10])
    assert cusum(values, mean=0, std=1) == (9, 4)


def test_a_small_step_back_does_not_restart_the_climb():
    values = np.array([1.5, 1.5, -0.5, *[1.5] * 10])
    assert cusum(values, mean=0, std=1) == (7, 0)


def test_one_huge_value_is_enough():
    assert cusum(np.array([0.0, 0.0, 9.0, 0.0]), mean=0, std=1) == (2, 2)


def test_values_that_are_too_low_are_no_alarm():
    assert cusum(np.full(100, -3.0), mean=0, std=1) == (None, None)
    assert cusum(np.array([]), mean=0, std=1) == (None, None)


def test_allowance_and_limit_can_be_chosen():
    values = np.full(50, 1.0)
    assert cusum(values, 0, 1, k=1.0, h=1.0) == (None, None)
    assert cusum(values, 0, 1, k=0.75, h=1.0) == (4, 0)


def test_a_shift_of_one_is_found_within_days_and_calm_is_kept():
    rng = np.random.default_rng(0)
    late = [cusum(rng.normal(1, 1, 200), 0, 1)[0] for _ in range(400)]
    assert 8 < np.mean(late) < 12.5
    calm = [cusum(rng.normal(0, 1, 100), 0, 1)[0] is None for _ in range(400)]
    assert np.mean(calm) > 0.85
