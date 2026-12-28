import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
best_actions, alarm_from = mod.best_actions, mod.alarm_from


def test_if_all_mistakes_are_equal_the_likely_class_wins():
    P = np.random.default_rng(0).dirichlet(np.ones(4), size=20)
    actions, risks = best_actions(P, 1 - np.eye(4))
    assert np.array_equal(actions, P.argmax(axis=1)) and np.allclose(
        risks, 1 - P.max(axis=1)
    )


def test_an_unlikely_disaster_decides():
    actions, risks = best_actions(
        np.array([[0.9, 0.1]]), np.array([[0.0, 5.0], [1000.0, 0.0]])
    )
    assert actions.tolist() == [1] and np.allclose(risks, [4.5])


def test_the_truth_is_in_the_rows_of_the_table():
    # Class 0 is certain, so only the first row of the table counts.
    actions, risks = best_actions(
        np.array([[1.0, 0.0]]), np.array([[3.0, 1.0], [0.0, 9.0]])
    )
    assert actions.tolist() == [1] and risks.tolist() == [1]


def test_there_may_be_more_actions_than_classes_or_fewer():
    rng = np.random.default_rng(1)
    for K, A in ((2, 5), (4, 3), (3, 1)):
        P, costs = rng.dirichlet(np.ones(K), size=9), rng.uniform(0, 10, size=(K, A))
        table = [
            [sum(p[k] * costs[k, a] for k in range(K)) for a in range(A)] for p in P
        ]
        actions, risks = best_actions(P, costs)
        assert actions.shape == risks.shape == (9,)
        assert actions.tolist() == [
            row.index(min(row)) for row in table
        ] and np.allclose(risks, np.min(table, axis=1))


def test_asking_wins_where_the_doubt_is_large():
    costs = np.array([[0.0, 1.0, 0.25], [1.0, 0.0, 0.25]])
    p = np.linspace(0, 1, 11)
    actions, _ = best_actions(np.column_stack([1 - p, p]), costs)
    assert actions.tolist() == [0, 0, 0, 2, 2, 2, 2, 2, 1, 1, 1]


def test_equal_costs_give_the_smallest_number():
    actions, _ = best_actions(
        np.array([[0.5, 0.5]]), np.array([[4.0, 2.0, 2.0], [4.0, 2.0, 2.0]])
    )
    assert actions.tolist() == [1]


def test_the_border_of_the_alarm():
    assert alarm_from(1, 1) == 0.5 and alarm_from(
        miss=9, false_alarm=1
    ) == pytest.approx(0.1)
    assert type(alarm_from(3, 1)) is float


def test_at_the_border_both_actions_cost_the_same():
    for miss, false in ((200, 5), (1, 40)):
        p = alarm_from(miss, false)
        costs = np.array([[0.0, false], [miss, 0.0]])
        below, above = best_actions(
            np.array([[1 - p + 1e-6, p - 1e-6], [1 - p - 1e-6, p + 1e-6]]), costs
        )[0]
        assert (below, above) == (0, 1)
