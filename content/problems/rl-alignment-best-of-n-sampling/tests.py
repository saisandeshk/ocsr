import itertools

import numpy as np
import pytest
from solution import best_of_n, gain_and_cost


def by_trying_all(probs, rewards, n):
    shown = np.zeros(len(probs))
    for draw in itertools.product(range(len(probs)), repeat=n):
        first_best = max(draw, key=lambda k: rewards[k])
        shown[first_best] += np.prod(probs[list(draw)])
    return shown


def test_two_answers_and_two_attempts_by_hand():
    # The bad one is shown only if it comes twice: 0.75 squared
    np.testing.assert_allclose(
        best_of_n(np.array([0.75, 0.25]), np.array([0.0, 1.0]), 2), [0.5625, 0.4375]
    )


def test_one_attempt_is_the_model_itself():
    probs = np.array([0.2, 0.5, 0.3])
    np.testing.assert_allclose(best_of_n(probs, np.array([3.0, 1.0, 1.0]), 1), probs)
    assert gain_and_cost(probs, np.array([3.0, 1.0, 1.0]), 1) == pytest.approx(
        (0.0, 0.0), abs=1e-12
    )


def test_the_answers_need_no_order():
    probs, rewards = np.array([0.1, 0.4, 0.2, 0.3]), np.array([2.0, -1.0, 5.0, 0.5])
    for n in (2, 3, 5):
        np.testing.assert_allclose(
            best_of_n(probs, rewards, n), by_trying_all(probs, rewards, n), atol=1e-12
        )


def test_equally_good_answers_share_by_their_probability():
    probs, rewards = np.array([0.3, 0.1, 0.4, 0.2]), np.array([1.0, 1.0, 0.0, 2.0])
    new = best_of_n(probs, rewards, 3)
    np.testing.assert_allclose(new, by_trying_all(probs, rewards, 3), atol=1e-12)
    assert new[0] == pytest.approx(3 * new[1])


def test_the_new_probabilities_add_up_to_one():
    rng = np.random.default_rng(0)
    probs = rng.dirichlet(np.ones(20))
    rewards = rng.integers(0, 6, size=20).astype(float)
    for n in (1, 7, 100):
        assert best_of_n(probs, rewards, n).sum() == pytest.approx(1.0)


def test_equal_rewards_everywhere_change_nothing():
    probs = np.array([0.7, 0.2, 0.1])
    np.testing.assert_allclose(best_of_n(probs, np.ones(3), 50), probs)
    assert gain_and_cost(probs, np.ones(3), 50) == pytest.approx((0.0, 0.0), abs=1e-12)


def test_gain_and_cost_of_a_small_case():
    probs, rewards = np.array([0.75, 0.25]), np.array([2.0, 10.0])
    gain, cost = gain_and_cost(probs, rewards, 2)
    assert gain == pytest.approx((0.4375 - 0.25) * 8)
    assert cost == pytest.approx(0.5625 * np.log(0.75) + 0.4375 * np.log(1.75))


def test_many_attempts_always_find_the_best_answer():
    probs, rewards = np.array([0.5, 0.45, 0.05]), np.array([0.0, 1.0, 2.0])
    gain, cost = gain_and_cost(probs, rewards, 100_000)
    assert gain == pytest.approx(2 - 0.55)
    assert cost == pytest.approx(np.log(20))


def test_the_cost_is_nearly_a_logarithm_for_many_rare_answers():
    K = 20_000
    _, cost = gain_and_cost(np.full(K, 1 / K), np.arange(K, dtype=float), 16)
    assert cost == pytest.approx(np.log(16) - 15 / 16, abs=1e-3)
