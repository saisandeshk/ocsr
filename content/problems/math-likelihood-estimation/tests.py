import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
log_likelihood = _module.log_likelihood
best_rate = _module.best_rate


def simulated(N, mean, end, seed=0):
    """Customers with a true mean stay, seen until the day `end`."""
    stay = np.random.default_rng(seed).exponential(mean, size=N)
    return np.minimum(stay, end), stay <= end


def test_one_who_left_and_one_who_stayed():
    got = log_likelihood(0.5, np.array([2.0, 4.0]), np.array([True, False]))
    assert np.isclose(got, math.log(0.5 * math.exp(-1) * math.exp(-2))) and isinstance(
        got, float
    )


def test_everybody_has_left():
    days = np.array([1.0, 2.0, 6.0])
    # Then the mean stay is the plain mean.
    assert np.isclose(best_rate(days, np.ones(3, bool)), 1 / 3)


def test_agrees_with_the_product_for_a_few_customers():
    days, left = simulated(12, 30, 40, seed=1)
    for rate in (0.01, 0.05, 2.0):
        product = 1.0
        for t, gone in zip(days, left):
            product *= (rate if gone else 1) * math.exp(-rate * t)
        assert np.isclose(log_likelihood(rate, days, left), math.log(product)), rate


def test_no_other_rate_explains_the_data_better():
    for seed in range(5):
        days, left = simulated(50, 20, 15, seed=seed)
        best = best_rate(days, left)
        for factor in (0.5, 0.99, 1.01, 3):
            assert log_likelihood(best, days, left) > log_likelihood(
                factor * best, days, left
            )


def test_the_true_mean_is_found_though_most_are_still_there():
    days, left = simulated(100_000, 200, 50)
    assert left.mean() < 0.25 and 194 < 1 / best_rate(days, left) < 206


def test_a_million_customers():
    days, left = simulated(1_000_000, 100, 90)
    got = log_likelihood(0.01, days, left)
    assert np.isfinite(got) and np.isclose(
        got, left.sum() * math.log(0.01) - 0.01 * days.sum()
    )


def test_nobody_has_left_yet():
    assert best_rate(np.array([5, 9]), np.array([False, False])) == 0


def test_the_inputs_stay_as_they_were():
    days, left = np.array([3, 4]), np.array([True, False])
    best_rate(days, left)
    log_likelihood(0.1, days, left)
    assert days.tolist() == [3, 4] and left.tolist() == [True, False]
