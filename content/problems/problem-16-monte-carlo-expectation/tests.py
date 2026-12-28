import numpy as np

from _load import load_solution

_module = load_solution(__file__)
mean_profit = _module.mean_profit
best_number = _module.best_number


def test_three_days_by_hand():
    # Baked 10, sold 5, 10 and 10: (15 + 30 + 30) / 3 - 10.
    got = mean_profit(10, np.array([5, 10, 40]), cost=1.0, price=3.0)
    assert np.isclose(got, 15) and isinstance(got, float)


def test_the_average_day_promises_too_much():
    demand = np.array([0, 200])
    assert np.isclose(mean_profit(100, demand, 0.5, 2.0), 50)
    assert np.isclose(mean_profit(100, np.array([100, 100]), 0.5, 2.0), 150)


def test_a_day_on_which_nobody_comes():
    assert (
        np.isclose(mean_profit(20, np.zeros(4), 0.5, 2.0), -10)
        and mean_profit(0, np.array([5]), 0.5, 2.0) == 0
    )


def test_the_best_of_a_few_options():
    demand = np.array([10, 20, 30])
    # Profits: 10 for 10, 40/3 for 20, 10 for 30.
    assert best_number(np.array([30, 10, 20]), demand, 1.0, 2.0) == 20
    assert isinstance(best_number(np.array([30, 10, 20]), demand, 1.0, 2.0), int)


def test_the_shelf_runs_out_on_the_right_share_of_days():
    demand = np.arange(1, 101)
    for cost, price in ((1, 4), (0.3, 2), (3, 4)):
        # One more pays as long as it is sold on more than the share
        # cost / price of all days.
        b = best_number(np.arange(1, 101), demand, cost, price)
        assert (
            np.mean(demand > b) <= cost / price + 1e-9
            and np.mean(demand > b - 1) >= cost / price - 1e-9
        ), cost


def test_the_first_of_equally_good_options():
    # One more costs 1 and brings 2 on half of the days.
    assert best_number(np.array([7, 5, 6]), np.array([5, 10]), 1.0, 2.0) == 7


def test_nothing_is_changed():
    options, demand = np.array([1, 2]), np.array([3, 1])
    best_number(options, demand, 0.5, 1.0)
    assert options.tolist() == [1, 2] and demand.tolist() == [3, 1]
