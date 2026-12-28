import math

from _load import load_solution

mod = load_solution(__file__)
run, best_clock = mod.run, mod.best_clock

CHIP = {"top": 10.0, "idle": 4.0, "work": 16.0}


def test_at_the_full_clock_both_powers_count():
    assert run(CHIP, 10.0, 100.0, 0.0) == (10.0, 200.0)


def test_half_the_clock_needs_an_eighth_of_the_power():
    seconds, joules = run(CHIP, 5.0, 100.0, 0.0)
    assert seconds == 20 and math.isclose(joules, 20 * (4 + 2))


def test_waiting_for_the_memory_does_not_depend_on_the_clock():
    for clock in (2.0, 5.0, 10.0):
        assert run(CHIP, clock, 0.0, 3.0)[0] == 3.0
    assert run(CHIP, 5.0, 10.0, 3.0)[0] == 5.0


def test_the_lowest_clock_is_not_always_the_best():
    clocks = [1.0, 2.0, 4.0, 5.0, 6.0, 8.0, 10.0]
    # 4 W of idling against 16 W times the third power:
    # the lowest point is at half the clock.
    assert best_clock(CHIP, 100.0, 0.0, clocks, limit=1000) == 5.0


def test_a_limit_forces_a_higher_clock():
    clocks = [10.0, 8.0, 5.0, 4.0]
    assert best_clock(CHIP, 100.0, 0.0, clocks, limit=12.5) == 8.0
    assert best_clock(CHIP, 100.0, 0.0, clocks, limit=12.4) == 10.0


def test_no_clock_is_fast_enough():
    assert best_clock(CHIP, 100.0, 1.0, [5.0, 10.0], limit=10.9) is None


def test_a_job_that_waits_wants_a_lower_clock():
    clocks = [2.0, 3.0, 4.0, 5.0, 6.0, 7.0]
    assert best_clock(CHIP, 10.0, 30.0, clocks, limit=99) < best_clock(
        CHIP, 100.0, 0.0, clocks, limit=99
    )


def test_equal_energy_is_decided_by_speed():
    chip = {"top": 10.0, "idle": 0.0, "work": 0.0}
    assert best_clock(chip, 100.0, 0.0, [2.0, 8.0, 5.0], limit=99) == 8.0
