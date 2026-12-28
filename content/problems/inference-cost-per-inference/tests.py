import math
import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
bill, best = mod.bill, mod.best_reservation


def test_the_bill_of_a_few_hours():
    # Three hours with 2 reserved ones: 6 at 1 each, and 3 more at 10 each.
    assert bill(np.array([1, 2, 5]), 2, 1.0, 10.0) == 36
    assert (
        bill(np.array([1, 2, 5]), 0, 1.0, 10.0) == 80
        and bill(np.array([1, 2, 5]), 5, 1.0, 10.0) == 15
    )


def test_a_steady_demand_is_reserved_completely():
    assert best(np.full(24, 7), 1.8, 4.0) == 7


def test_a_rare_peak_is_not_reserved():
    assert best(np.array([3] * 23 + [100]), 1.8, 4.0) == 3


def test_the_share_of_the_hours_decides():
    demand = np.array([1] * 5 + [9] * 5)
    assert best(demand, 0.49, 1.0) == 9 and best(demand, 0.51, 1.0) == 1


def test_a_draw_takes_the_smaller_number():
    demand = np.array([1] * 5 + [9] * 5)
    assert (
        bill(demand, 1, 0.5, 1.0) == bill(demand, 9, 0.5, 1.0)
        and best(demand, 0.5, 1.0) == 1
    )


def test_a_reservation_that_is_too_expensive():
    assert (
        best(np.array([5, 5, 5]), 4.0, 4.0) == 0
        and best(np.array([5, 5, 5]), 9.0, 4.0) == 0
    )


def test_no_other_number_has_a_smaller_bill():
    rng = np.random.default_rng(0)
    for _ in range(60):
        demand = rng.integers(0, 25, rng.integers(1, 40))
        reserved, on_demand = rng.integers(1, 9, 2) / 4
        got = best(demand, reserved, on_demand)
        bills = [bill(demand, r, reserved, on_demand) for r in range(27)]
        assert type(got) is int and math.isclose(bills[got], min(bills))
        assert all(b > bills[got] + 1e-9 for b in bills[:got])


def test_a_year_with_large_numbers():
    demand = np.random.default_rng(1).integers(0, 1_000_000, 8760)
    began = time.thread_time()
    got = best(demand, 1.8, 4.0)
    assert time.thread_time() - began < 1
    assert abs(np.mean(demand > got) - 0.45) < 0.001


def test_the_demand_is_not_changed():
    demand = np.array([5, 1, 3])
    best(demand, 1.0, 2.0)
    assert demand.tolist() == [5, 1, 3]
