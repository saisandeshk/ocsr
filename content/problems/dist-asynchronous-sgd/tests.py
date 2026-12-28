import math

from _load import load_solution

mod = load_solution(__file__)
descend, works, largest_rate = mod.descend, mod.works, mod.largest_rate


def test_without_a_delay_it_is_gradient_descent():
    assert descend(lambda w: 2 * w, 8.0, 0.25, 0, 3) == [8, 4, 2, 1]


def test_the_first_steps_use_the_first_weight():
    # Two steps late: the slope at 1 is used three times,
    # and then the one after the first step.
    assert descend(lambda w: w, 1.0, 0.5, 2, 4) == [1, 0.5, 0, -0.5, -0.75]


def test_the_slope_is_asked_once_for_each_step():
    asked = []

    def slope(w):
        asked.append(w)
        return w

    path = descend(slope, 4.0, 0.5, 1, 3)
    assert asked == [4, 4, 2] and path == [4, 2, 0, -1]


def test_no_steps_leave_the_start():
    assert descend(lambda w: w, 3.0, 0.1, 5, 0) == [3.0]


def test_the_same_rate_works_on_time_and_fails_late():
    assert works(1.5, 0) and not works(1.5, 1)
    assert works(0.9, 1) and not works(0.9, 3)


def test_on_the_edge_it_does_not_work():
    # A rate of 2 without a delay jumps from 1 to -1 and back, forever.
    assert not works(2.0, 0) and not works(1.0, 1)


def test_the_largest_rate_agrees_with_the_formula():
    for delay in (0, 1, 2, 3, 5, 7, 10):
        limit = 2 * math.cos(math.pi * delay / (2 * delay + 1))
        rate = largest_rate(delay)
        assert rate < limit and limit - rate < 0.0101
