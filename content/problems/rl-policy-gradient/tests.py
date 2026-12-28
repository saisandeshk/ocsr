import numpy as np
import pytest
from solution import goal, gradient, values, visits

rng = np.random.default_rng(0)
S, A = 4, 3
P, R = rng.dirichlet(np.ones(S), size=(S, A)), rng.normal(size=(S, A))
THETA, START = rng.normal(size=(S, A)), rng.dirichlet(np.ones(S))
PI = np.exp(THETA) / np.exp(THETA).sum(axis=1, keepdims=True)


def test_one_state_that_is_never_left():
    # The player takes both actions equally often: 3 on average, forever
    V, Q = values(np.zeros((1, 2)), np.ones((1, 2, 1)), np.array([[2.0, 4.0]]), 0.5)
    np.testing.assert_allclose(V, [6])
    np.testing.assert_allclose(Q, [[5, 7]])


def test_the_value_of_a_state_is_the_mean_of_its_actions():
    V, Q = values(THETA, P, R, 0.9)
    np.testing.assert_allclose(V, (PI * Q).sum(axis=1))
    np.testing.assert_allclose(Q, R + 0.9 * np.einsum("sat,t->sa", P, V))


def test_the_visits_add_up_to_the_length_of_the_game():
    d = visits(THETA, P, 0.9, START)
    assert d.sum() == pytest.approx(10.0)
    # Step by step: the start, then one step, then two, each discounted
    now, total, step = START.copy(), np.zeros(S), np.einsum("sa,sat->st", PI, P)
    for k in range(400):
        total += 0.9**k * now
        now = now @ step
    np.testing.assert_allclose(d, total)


def test_the_goal_can_be_counted_in_two_ways():
    d = visits(THETA, P, 0.8, START)
    assert goal(THETA, P, R, 0.8, START) == pytest.approx(d @ (PI * R).sum(axis=1))


def test_the_theorem_agrees_with_small_steps():
    for gamma in (0.0, 0.5, 0.95):
        want = np.empty((S, A))
        for i in np.ndindex(S, A):
            step = np.zeros((S, A))
            step[i] = 1e-6
            up, down = (goal(THETA + s, P, R, gamma, START) for s in (step, -step))
            want[i] = (up - down) / 2e-6
        np.testing.assert_allclose(gradient(THETA, P, R, gamma, START), want, atol=1e-6)


def test_equally_good_actions_pull_nowhere():
    same_P, same_R = np.repeat(P[:, :1], A, axis=1), np.repeat(R[:, :1], A, axis=1)
    np.testing.assert_allclose(
        gradient(THETA, same_P, same_R, 0.9, START), 0, atol=1e-12
    )


def test_climbing_reaches_the_best_way_to_act():
    theta = np.zeros((S, A))
    for _ in range(3000):
        theta += 1.0 * gradient(theta, P, R, 0.7, START)
    V = np.zeros(S)
    for _ in range(200):
        V = (R + 0.7 * P @ V).max(axis=1)
    assert goal(theta, P, R, 0.7, START) == pytest.approx(START @ V, abs=0.01)


def test_large_scores_do_not_overflow():
    theta = np.zeros((S, A))
    theta[:, 1] = 1000.0
    assert np.isfinite(gradient(theta, P, R, 0.9, START)).all()


def test_nothing_that_is_passed_in_changes():
    before = THETA.copy(), P.copy(), START.copy()
    gradient(THETA, P, R, 0.9, START)
    for now, then in zip((THETA, P, START), before):
        np.testing.assert_array_equal(now, then)
