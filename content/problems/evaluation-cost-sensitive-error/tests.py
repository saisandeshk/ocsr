import numpy as np

from _load import load_solution

cost_sensitive_error = load_solution(__file__).cost_sensitive_error

COSTS = np.array([[0.0, 5.0], [200.0, 5.0]])


def test_a_miss_costs_more_than_a_false_alarm():
    assert cost_sensitive_error(np.array([1]), np.array([0]), COSTS) == 200.0
    assert cost_sensitive_error(np.array([0]), np.array([1]), COSTS) == 5.0


def test_the_mean_over_all_answers():
    truth, answer = np.array([0, 0, 1, 1]), np.array([0, 1, 0, 1])
    assert np.isclose(cost_sensitive_error(truth, answer, COSTS), 210 / 4)


def test_right_answers_can_cost_something_too():
    assert cost_sensitive_error(np.array([1, 1]), np.array([1, 1]), COSTS) == 5.0


def test_equal_costs_give_the_share_of_mistakes():
    truth, answer = np.array([0, 1, 1, 0, 1]), np.array([0, 1, 0, 0, 0])
    assert np.isclose(cost_sensitive_error(truth, answer, 1.0 - np.eye(2)), 2 / 5)


def test_three_classes_and_whole_numbers():
    costs = np.array([[0, 2, 9], [1, 0, 3], [4, 6, 0]])
    got = cost_sensitive_error(np.array([0, 1, 2]), np.array([2, 2, 1]), costs)
    assert np.isclose(got, (9 + 3 + 6) / 3)


def test_the_best_threshold_follows_from_the_costs():
    rng = np.random.default_rng(0)
    p = rng.random(200000)
    truth = (rng.random(200000) < p).astype(int)
    costs = np.array([[0.0, 1.0], [9.0, 0.0]])
    thresholds = np.linspace(0.02, 0.5, 25)
    means = [
        cost_sensitive_error(truth, (p >= t).astype(int), costs) for t in thresholds
    ]
    assert abs(thresholds[np.argmin(means)] - 0.1) < 0.03


def test_no_examples_cost_nothing():
    nobody = np.array([], dtype=int)
    assert cost_sensitive_error(nobody, nobody, COSTS) == 0.0


def test_the_result_is_a_float_and_nothing_is_changed():
    truth, answer, costs = np.array([0, 1]), np.array([1, 0]), COSTS.copy()
    assert type(cost_sensitive_error(truth, answer, costs)) is float
    assert (
        np.array_equal(truth, [0, 1])
        and np.array_equal(answer, [1, 0])
        and np.array_equal(costs, COSTS)
    )
