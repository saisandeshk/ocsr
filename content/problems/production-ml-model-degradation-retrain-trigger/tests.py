import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
daily_cost, best_interval = mod.daily_cost, mod.best_interval


def test_the_cost_of_each_interval():
    assert np.allclose(daily_cost(np.array([0.0, 2.0, 7.0]), 9.0), [9, 11 / 2, 18 / 3])


def test_the_cheapest_interval_counts_from_one():
    assert best_interval(np.array([0.0, 2.0, 7.0]), 9.0) == 2
    assert best_interval(np.array([1.0]), 5.0) == 1


def test_a_model_that_does_not_age_is_never_trained_again():
    assert best_interval(np.zeros(40), 100.0) == 40


def test_a_model_that_ages_at_once_is_trained_daily():
    assert best_interval(np.array([0.0, 50.0, 90.0, 99.0]), 10.0) == 1


def test_a_free_training_still_follows_the_formula():
    assert best_interval(np.array([3.0, 1.0, 1.0, 9.0]), 0.0) == 3


def test_of_equally_cheap_intervals_the_smallest_is_taken():
    assert best_interval(np.array([0.0, 4.0, 4.0]), 4.0) == 1


def test_it_agrees_with_the_rule_of_the_root():
    loss = 3.0 * np.arange(400)
    for training in (150, 2400, 20000):
        assert abs(best_interval(loss, training) - math.sqrt(2 * training / 3)) <= 1


def test_each_cost_is_the_mean_over_a_long_time():
    rng = np.random.default_rng(0)
    loss = np.sort(rng.random(12)) * 10
    costs = daily_cost(loss, 25.0)
    for T in (1, 5, 12):
        long_run = sum(
            (25.0 if day % T == 0 else 0) + loss[day % T] for day in range(60 * T)
        ) / (60 * T)
        assert math.isclose(costs[T - 1], long_run)


def test_the_loss_is_not_changed():
    loss = np.array([1.0, 2.0])
    best_interval(loss, 3.0)
    assert loss.tolist() == [1, 2]
