import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
exit_points, accuracy_and_cost = _module.exit_points, _module.accuracy_and_cost
cheapest_threshold = _module.cheapest_threshold

CONFIDENCES = np.array(
    [[0.9, 0.9, 0.9, 0.9], [0.5, 0.7, 0.6, 0.9], [0.2, 0.3, 0.4, 0.5]]
)


def _random(N=500, seed=0):
    # Later exits are surer and more often right.
    rng = np.random.default_rng(seed)
    skill = np.array([0.6, 0.75, 0.9])
    correct = rng.random((N, 3)) < skill
    confidences = np.clip(skill + 0.1 * correct + rng.normal(0, 0.15, (N, 3)), 0, 1)
    return confidences, correct, np.array([2.0, 5.0, 9.0])


def test_the_first_exit_that_is_sure():
    assert exit_points(CONFIDENCES, 0.6).tolist() == [0, 1, 3]


def test_the_threshold_itself_is_enough():
    assert exit_points(CONFIDENCES, 0.7).tolist() == [0, 1, 3]


def test_nobody_is_sure():
    # Not exit 0, which argmax gives for a row without True.
    assert exit_points(CONFIDENCES, 0.95).tolist() == [3, 3, 3]


def test_a_network_with_a_single_exit():
    assert exit_points(np.array([[0.1], [0.9]]), 0.5).tolist() == [0, 0]


def test_accuracy_and_cost_by_hand():
    correct = np.array(
        [
            [True, False, False],
            [False, False, True],
            [True, True, False],
            [False, True, True],
        ]
    )
    got = accuracy_and_cost(np.array([0, 2, 2, 1]), correct, np.array([1.0, 4.0, 10.0]))
    # Right, right, wrong, right. The costs are 1, 10, 10 and 4.
    assert np.allclose(got, [3 / 4, 25 / 4]) and all(
        type(part) is float for part in got
    )


def test_the_cheapest_that_is_good_enough():
    # Threshold 0.5: exits 0 and 0, half right, cost 1.
    # 0.7: exits 0 and 1, all right, cost 2. 0.95: cost 3.
    confidences = np.array([[0.9, 0.9], [0.6, 0.8]])
    correct = np.array([[True, True], [False, True]])
    costs = np.array([1.0, 3.0])
    for order in ([0.5, 0.7, 0.95], [0.95, 0.7, 0.5]):
        assert cheapest_threshold(confidences, correct, costs, order, 1.0) == 0.7
        assert cheapest_threshold(confidences, correct, costs, order, 0.5) == 0.5


def test_equal_costs_go_to_the_first():
    confidences, correct = np.array([[0.9, 0.9]]), np.array([[True, True]])
    for order in ([0.3, 0.2, 0.4], [0.4, 0.2, 0.3]):
        assert (
            cheapest_threshold(confidences, correct, np.array([1.0, 2.0]), order, 1.0)
            == order[0]
        )


def test_random_texts_against_plain_loops():
    confidences, correct, costs = _random()
    thresholds = np.linspace(0.3, 1.1, 41)
    best = None
    for threshold in thresholds:
        right = cost = 0
        for row, answers in zip(confidences, correct):
            exit = next((e for e in range(3) if row[e] >= threshold), 2)
            right += answers[exit]
            cost += costs[exit]
        if right / 500 >= 0.8 and (best is None or cost < best[0] - 1e-9):
            best = cost, threshold
    got = cheapest_threshold(confidences, correct, costs, thresholds, 0.8)
    assert got == best[1] and 0.4 < got < 1


def test_no_threshold_is_good_enough():
    confidences, correct, costs = _random(seed=1)
    with pytest.raises(ValueError):
        cheapest_threshold(confidences, correct, costs, [0.5, 0.9], 0.999)


def test_nothing_that_is_passed_in_changes():
    confidences, correct, costs = _random(N=20, seed=2)
    copies = confidences.copy(), correct.copy(), costs.copy()
    cheapest_threshold(confidences, correct, costs, [0.5, 0.9], 0.0)
    assert all(
        np.array_equal(a, b) for a, b in zip((confidences, correct, costs), copies)
    )
