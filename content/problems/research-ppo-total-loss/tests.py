import warnings

import numpy as np
import pytest
from solution import goal, gradient


def test_without_a_bonus_it_is_the_expected_reward():
    scores = np.log([0.5, 0.25, 0.25])
    assert goal(scores, np.array([2.0, 4.0, 0.0]), 0.0) == pytest.approx(2.0)


def test_the_bonus_is_beta_times_the_entropy():
    # Four equally likely answers have the entropy ln 4
    assert goal(np.full(4, 7.0), np.zeros(4), 0.5) == pytest.approx(0.5 * np.log(4))


def test_scores_and_rewards_may_be_shifted():
    scores, rewards = np.array([1.0, -2.0, 0.5]), np.array([0.3, 1.0, -1.0])
    assert goal(scores + 50, rewards, 0.2) == pytest.approx(goal(scores, rewards, 0.2))
    np.testing.assert_allclose(
        gradient(scores, rewards + 9, 0.2), gradient(scores, rewards, 0.2), atol=1e-12
    )


def test_the_gradient_without_a_bonus_by_hand():
    # p (r - mean) with the mean 1
    np.testing.assert_allclose(
        gradient(np.zeros(2), np.array([2.0, 0.0]), 0.0), [0.5, -0.5]
    )


def test_with_equal_rewards_it_flattens_the_model():
    g = gradient(np.array([2.0, 0.0, 0.0]), np.ones(3), 1.0)
    assert g[0] < 0 < g[1]
    assert g.sum() == pytest.approx(0.0, abs=1e-12)


def test_the_gradient_agrees_with_small_steps():
    rng = np.random.default_rng(0)
    for beta in (0.0, 0.1, 2.0):
        scores, rewards = rng.normal(size=6), rng.normal(size=6)
        want = [
            (goal(scores + d, rewards, beta) - goal(scores - d, rewards, beta)) / 2e-6
            for d in 1e-6 * np.eye(6)
        ]
        np.testing.assert_allclose(gradient(scores, rewards, beta), want, atol=1e-7)


def test_at_the_best_model_nothing_pulls_any_more():
    rewards = np.array([1.0, 0.9, 0.0, -3.0])
    np.testing.assert_allclose(gradient(rewards / 0.3 + 5, rewards, 0.3), 0, atol=1e-12)
    best = goal(rewards / 0.3, rewards, 0.3)
    for other in np.random.default_rng(1).normal(size=(20, 4)):
        assert goal(other, rewards, 0.3) < best


def test_scores_far_apart_give_no_nan_and_no_warning():
    scores = np.array([1000.0, 0.0, -500.0])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert goal(scores, np.array([2.0, 5.0, 1.0]), 0.1) == pytest.approx(2.0)
        np.testing.assert_allclose(
            gradient(scores, np.array([2.0, 5.0, 1.0]), 0.1), 0, atol=1e-12
        )
