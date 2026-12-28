import numpy as np
import pytest
from solution import best_within, implied_rewards, tilt

rng = np.random.default_rng(0)
REF, REWARDS = rng.dirichlet(np.ones(6)), rng.normal(size=6)


def kl(p, q):
    return float(np.sum(p[p > 0] * np.log(p[p > 0] / q[p > 0])))


def test_a_reward_of_beta_times_ln_two_doubles_the_odds():
    np.testing.assert_allclose(
        tilt(np.array([0.5, 0.5]), np.array([0.3 * np.log(2), 0.0]), 0.3),
        [2 / 3, 1 / 3],
    )


def test_equal_rewards_leave_the_model_alone():
    np.testing.assert_allclose(tilt(REF, np.full(6, 9.0), 0.1), REF)


def test_the_tilted_model_beats_all_others():
    beta = 0.4
    goal = lambda p: p @ REWARDS - beta * kl(p, REF)
    best = goal(tilt(REF, REWARDS, beta))
    assert all(goal(p) < best for p in rng.dirichlet(np.ones(6), size=200))


def test_large_rewards_do_not_overflow():
    p = tilt(np.array([0.9, 0.1]), np.array([0.0, 5.0]), 1e-3)
    np.testing.assert_allclose(p, [0, 1], atol=1e-12)


def test_the_rewards_are_read_back_up_to_a_constant():
    r = implied_rewards(tilt(REF, REWARDS, 0.7), REF, 0.7)
    np.testing.assert_allclose(r - r[2], REWARDS - REWARDS[2])
    assert REF @ r == pytest.approx(0.0, abs=1e-12)


def test_an_unchanged_model_implies_no_reward():
    np.testing.assert_allclose(implied_rewards(REF, REF, 2.0), 0, atol=1e-12)


def test_the_distance_is_used_up():
    for limit in (0.001, 0.05, 0.4):
        p = best_within(REF, REWARDS, limit)
        assert p.sum() == pytest.approx(1.0)
        assert kl(p, REF) == pytest.approx(limit, abs=1e-6)


def test_no_model_within_the_distance_gets_more():
    limit = 0.2
    best = best_within(REF, REWARDS, limit) @ REWARDS
    near = 0.6 * REF + 0.4 * rng.dirichlet(np.ones(6), size=3000)
    inside = [p for p in near if kl(p, REF) <= limit]
    assert len(inside) > 100
    assert max(p @ REWARDS for p in inside) < best + 1e-9


def test_a_wider_limit_never_gives_less():
    got = [
        best_within(REF, REWARDS, limit) @ REWARDS for limit in (0.01, 0.1, 0.3, 0.6)
    ]
    assert got == sorted(got)
