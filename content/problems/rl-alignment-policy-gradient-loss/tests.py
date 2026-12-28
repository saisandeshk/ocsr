import itertools

import numpy as np
import pytest
from solution import advantages, policy_gradient_loss

ALL = np.ones((2, 3), dtype=bool)


def test_each_answer_is_compared_with_the_mean_of_the_others():
    # 9 against (1 + 2) / 2, 1 against (9 + 2) / 2, 2 against (9 + 1) / 2
    np.testing.assert_allclose(advantages(np.array([9.0, 1.0, 2.0])), [7.5, -4.5, -3.0])


def test_two_answers_are_compared_with_each_other():
    np.testing.assert_allclose(advantages(np.array([1.0, 0.0])), [1.0, -1.0])


def test_points_for_everybody_change_nothing():
    rewards = np.array([3.0, -1.0, 0.5, 2.0])
    np.testing.assert_allclose(advantages(rewards + 100), advantages(rewards))
    np.testing.assert_allclose(advantages(np.full(5, 7.0)), np.zeros(5), atol=1e-12)


def test_whole_numbers_are_rewards_too():
    np.testing.assert_allclose(
        advantages(np.array([1, 0, 0, 0])), [1, -1 / 3, -1 / 3, -1 / 3]
    )


def test_the_loss_of_two_short_answers_by_hand():
    logprobs = np.array([[-1.0, -2.0, -0.5], [-0.5, -0.5, -1.0]])
    # Advantages 4 and -4, answers -3.5 and -2: -(4 * -3.5 + -4 * -2) / 2
    loss = policy_gradient_loss(logprobs, ALL, np.array([5.0, 1.0]))
    assert loss == pytest.approx(3.0)
    assert isinstance(loss, float)


def test_the_question_and_the_filler_do_not_count():
    logprobs = np.array([[-9.0, -1.0, -np.inf], [-7.0, -2.0, -3.0]])
    written = np.array([[False, True, False], [False, True, True]])
    assert policy_gradient_loss(
        logprobs, written, np.array([1.0, 0.0])
    ) == pytest.approx(-(-1 + 5) / 2)


def test_a_longer_answer_counts_with_all_of_its_tokens():
    logprobs = -np.ones((2, 6))
    written = np.arange(6) < np.array([[2], [6]])
    # The sums are -2 and -6. With means, the loss would be 0.
    assert policy_gradient_loss(
        logprobs, written, np.array([1.0, 0.0])
    ) == pytest.approx(-(-2 + 6) / 2)


def test_on_average_it_climbs_towards_the_higher_reward():
    p, points = np.array([0.5, 0.3, 0.2]), np.array([10.0, 11.0, 14.0])
    mean = np.zeros(3)
    for drawn in itertools.product(range(3), repeat=3):
        drawn = list(drawn)
        step = np.mean(
            advantages(points[drawn])[:, None] * (np.eye(3)[drawn] - p), axis=0
        )
        mean += np.prod(p[drawn]) * step
    np.testing.assert_allclose(mean, p * (points - p @ points), atol=1e-12)


def test_nothing_that_is_passed_in_changes():
    logprobs, written, rewards = (
        np.array([[-1.0, -np.inf]] * 2),
        np.array([[True, False]] * 2),
        np.array([1.0, 2.0]),
    )
    policy_gradient_loss(logprobs, written, rewards)
    assert np.isinf(logprobs[0, 1]) and rewards.tolist() == [1.0, 2.0]
