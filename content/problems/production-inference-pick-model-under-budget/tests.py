import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
cascade, best_limit = mod.cascade, mod.best_limit

SURE = np.array([0.9, 0.2, 0.6, 0.4])
SMALL = np.array([True, False, True, False])
LARGE = np.array([True, True, False, True])


def test_the_two_ends_are_one_model_alone():
    assert cascade(SURE, SMALL, LARGE, (1, 10), -math.inf) == (0.5, 1)
    assert cascade(SURE, SMALL, LARGE, (1, 10), math.inf) == (0.75, 11)


def test_doubtful_questions_go_on_and_cost_both():
    assert cascade(SURE, SMALL, LARGE, (1, 10), 0.5) == (1.0, 6)


def test_the_limit_itself_is_sure_enough():
    assert cascade(SURE, SMALL, LARGE, (1, 10), 0.6) == (1.0, 6)
    assert cascade(SURE, SMALL, LARGE, (1, 10), 0.61) == (0.75, 8.5)


def test_the_best_limit_within_a_budget():
    assert best_limit(SURE, SMALL, LARGE, (1, 10), budget=100) == 0.6
    assert best_limit(SURE, SMALL, LARGE, (1, 10), budget=6) == 0.6
    assert best_limit(SURE, SMALL, LARGE, (1, 10), budget=5.9) == 0.4


def test_no_limit_fits_a_tiny_budget():
    assert best_limit(SURE, SMALL, LARGE, (1, 10), budget=0.5) is None


def test_equal_accuracy_takes_the_cheaper_one():
    both = np.array([True, True, True])
    assert best_limit(np.array([0.1, 0.5, 0.9]), both, both, (1, 10), budget=100) == 0.1


def test_asking_both_every_time_is_an_option():
    small, large = np.zeros(3, dtype=bool), np.ones(3, dtype=bool)
    assert (
        best_limit(np.array([0.1, 0.5, 0.9]), small, large, (1, 10), budget=11)
        == math.inf
    )


def test_it_is_the_best_of_all_limits():
    rng = np.random.default_rng(0)
    for _ in range(20):
        sure = rng.integers(0, 6, 40) / 5
        small, large = rng.random((2, 40)) < 0.6
        got = best_limit(sure, small, large, (2, 9), budget=7)
        accuracy, cost = cascade(sure, small, large, (2, 9), got)
        assert cost <= 7
        for limit in [*sure, math.inf]:
            other, price = cascade(sure, small, large, (2, 9), limit)
            assert price > 7 or (other, -price) <= (accuracy + 1e-12, -cost + 1e-12)


def test_a_cascade_can_beat_both_models():
    rng = np.random.default_rng(1)
    hard = rng.random(4000)
    small, large = rng.random(4000) > hard, rng.random(4000) > 0.3
    limit = best_limit(1 - hard, small, large, (1, 20), budget=21)
    accuracy, cost = cascade(1 - hard, small, large, (1, 20), limit)
    assert accuracy > max(small.mean(), large.mean()) + 0.03 and cost < 20
