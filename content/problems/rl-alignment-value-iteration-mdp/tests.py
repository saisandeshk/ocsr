import itertools

import numpy as np
from solution import action_values, plan


def world(S=5, A=3, seed=0):
    rng = np.random.default_rng(seed)
    return rng.dirichlet(np.ones(S), size=(S, A)), rng.normal(size=(S, A))


def test_an_action_is_worth_its_reward_and_where_it_leads():
    P = np.array([[[0.0, 1.0], [0.5, 0.5]], [[1.0, 0.0], [0.0, 1.0]]])
    Q = action_values(
        np.array([10.0, 20.0]), P, np.array([[1.0, 2.0], [3.0, 4.0]]), 0.5
    )
    np.testing.assert_allclose(Q, [[11, 9.5], [8, 14]])


def test_waiting_for_the_larger_reward_can_pay_off():
    # Action 0 takes 1 and ends the game. Action 1 waits, and then 5 comes.
    P, R = np.zeros((3, 2, 3)), np.zeros((3, 2))
    P[0, 0, 2] = P[0, 1, 1] = P[1, :, 2] = P[2, :, 2] = 1.0
    R[0, 0], R[1] = 1.0, 5.0
    for gamma, action, worth in ((0.9, 1, 4.5), (0.1, 0, 1.0)):
        V, best, _ = plan(P, R, gamma)
        assert best[0] == action
        np.testing.assert_allclose(V, [worth, 5, 0])


def test_the_values_solve_both_equations():
    P, R = world()
    V, best, _ = plan(P, R, 0.9, tolerance=1e-12)
    Q = R + 0.9 * np.einsum("sat,t->sa", P, V)
    np.testing.assert_allclose(V, Q.max(axis=1), atol=1e-9)
    np.testing.assert_array_equal(best, Q.argmax(axis=1))


def test_no_other_way_to_act_is_better():
    P, R = world(S=4, A=2, seed=3)
    V, _, _ = plan(P, R, 0.8, tolerance=1e-12)
    for choice in itertools.product(range(2), repeat=4):
        at = np.arange(4), list(choice)
        value = np.linalg.solve(np.eye(4) - 0.8 * P[at], R[at])
        assert (value <= V + 1e-9).all()


def test_the_rounds_are_counted_with_the_last_one():
    # One state that pays 1 forever: 1, 1.5, 1.75, ... The change halves each time.
    P, R = np.ones((1, 1, 1)), np.ones((1, 1))
    V, _, rounds = plan(P, R, 0.5, tolerance=0.25)
    assert rounds == 3
    np.testing.assert_allclose(V, [1.75])


def test_values_can_also_fall_from_round_to_round():
    # The same world with a cost: -1, -1.5, -1.75, ...
    V, _, rounds = plan(np.ones((1, 1, 1)), -np.ones((1, 1)), 0.5, tolerance=0.25)
    assert rounds == 3
    np.testing.assert_allclose(V, [-1.75])


def test_without_looking_ahead_one_round_and_a_check_are_enough():
    P, R = world(seed=1)
    V, best, rounds = plan(P, R, 0.0)
    np.testing.assert_allclose(V, R.max(axis=1))
    assert rounds == 2


def test_equally_good_actions_give_the_first():
    P = np.ones((1, 3, 1))
    _, best, _ = plan(P, np.array([[1.0, 2.0, 2.0]]), 0.5)
    assert best.tolist() == [1]


def test_the_world_is_not_changed():
    P, R = world()
    before = P.copy(), R.copy()
    plan(P, R, 0.5)
    np.testing.assert_array_equal(P, before[0])
    np.testing.assert_array_equal(R, before[1])
