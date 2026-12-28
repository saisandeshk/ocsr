import math

from _load import load_solution

_module = load_solution(__file__)
sgdr_position, restart_lr, steps_to_run = _module.sgdr_position, _module.restart_lr, _module.steps_to_run


def test_inside_the_first_cycle():
    assert sgdr_position(0, 10, 2) == (0, 10) and sgdr_position(9, 10, 2) == (9, 10)


def test_a_restart_belongs_to_the_new_cycle():
    assert sgdr_position(10, 10, 2) == (0, 20) and sgdr_position(29, 10, 2) == (19, 20)


def test_cycles_that_grow_by_three():
    # The cycles take 4, 12 and 36 steps and begin at 0, 4, 16 and 52.
    assert [sgdr_position(t, 4, 3) for t in (4, 15, 16, 51, 52)] == [(0, 12), (11, 12), (0, 36), (35, 36), (0, 108)]


def test_cycles_of_equal_length():
    assert [sgdr_position(t, 5, 1) for t in (4, 5, 23)] == [(4, 5), (0, 5), (3, 5)]


def test_every_step_against_a_walk():
    now, length = 0, 3
    for t in range(500):
        got = sgdr_position(t, 3, 2)
        assert got == (now, length) and all(type(part) is int for part in got)
        now += 1
        if now == length:
            now, length = 0, length * 2


def test_the_rate_by_hand():
    # The cosine at 0, a third and a half of a cycle: 1, 1/2 and 0.
    got = [restart_lr(t, 6, 2, 0.9, 0.1) for t in (0, 2, 3, 6, 10, 12)]
    assert all(math.isclose(a, b) for a, b in zip(got, [0.9, 0.7, 0.5, 0.9, 0.7, 0.5]))


def test_the_rate_falls_and_jumps():
    rates = [restart_lr(t, 8, 2, 1.0) for t in range(56)]
    up = [t for t in range(1, 56) if rates[t] > rates[t - 1]]
    assert up == [8, 24] and rates[8] == rates[24] == 1.0 and 0 < rates[55] < 0.01


def test_where_to_stop():
    # Cycles end after 10, 30, 70 and 150 steps.
    got = [steps_to_run(budget, 10, 2) for budget in (10, 29, 30, 31, 100, 149, 150)]
    assert got == [10, 10, 30, 30, 70, 70, 150]


def test_a_budget_that_is_too_small():
    assert steps_to_run(9, 10, 2) == 0 and steps_to_run(0, 10, 2) == 0


def test_stops_for_equal_cycles():
    assert [steps_to_run(budget, 7, 1) for budget in (6, 7, 20, 21)] == [0, 7, 14, 21]
