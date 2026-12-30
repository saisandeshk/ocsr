import math
import random

from _load import load_solution

_module = load_solution(__file__)
cost_per_success, pareto_front = _module.cost_per_success, _module.pareto_front


def _by_definition(points):
    def beats(a, b):
        return a[0] <= b[0] and a[1] >= b[1] and a != b

    return [i for i, p in enumerate(points) if not any(beats(q, p) for q in points)]


def test_failed_runs_are_paid_for():
    assert math.isclose(
        cost_per_success([1.0, 2.0, 3.0, 4.0], [True, False, True, False]), 5
    )
    assert math.isclose(cost_per_success([1.0, 9.0], [True, False]), 10)
    assert math.isclose(cost_per_success([1.0, 2.0], [True, True]), 1.5)


def test_no_success_has_no_price():
    assert cost_per_success([1.0, 1.0], [False, False]) == math.inf
    assert cost_per_success([], []) == math.inf


def test_cheaper_and_better_wins():
    assert pareto_front([(5.0, 0.4), (2.0, 0.8)]) == [1]


def test_more_money_for_more_success_stays():
    assert pareto_front([(5.0, 0.8), (2.0, 0.4), (3.0, 0.5)]) == [0, 1, 2]


def test_equal_in_one_and_better_in_the_other():
    assert pareto_front([(1.0, 0.5), (1.0, 0.6)]) == [1]
    assert pareto_front([(2.0, 0.6), (1.0, 0.6)]) == [1]


def test_twins_stay_together():
    assert pareto_front([(1.0, 0.5), (1.0, 0.5)]) == [0, 1]
    assert pareto_front([(3.0, 0.9), (1.0, 0.5), (3.0, 0.9)]) == [0, 1, 2]


def test_twins_go_together():
    assert pareto_front([(2.0, 0.5), (1.0, 0.6), (2.0, 0.5)]) == [1]


def test_a_small_picture_by_hand():
    # 2 is beaten by 0, 4 by 3 at the same cost, 5 by 1 with the same rate.
    assert pareto_front(
        [(1.0, 0.4), (3.0, 0.7), (2.0, 0.35), (5.0, 0.8), (5.0, 0.7), (4.0, 0.7)]
    ) == [0, 1, 3]


def test_no_points_and_one_point():
    assert pareto_front([]) == [] and pareto_front([(7.0, 0.0)]) == [0]


def test_random_points_against_the_definition():
    rng = random.Random(0)
    for n in range(1, 60):
        # Few different values, so that ties and twins are frequent.
        points = [(rng.randint(1, 8), rng.randint(0, 8) / 8) for _ in range(n)]
        assert pareto_front(points) == _by_definition(points)


def test_the_points_stay_as_they_were():
    points = [(3.0, 0.1), (1.0, 0.2), (2.0, 0.9)]
    pareto_front(points)
    assert points == [(3.0, 0.1), (1.0, 0.2), (2.0, 0.9)]
