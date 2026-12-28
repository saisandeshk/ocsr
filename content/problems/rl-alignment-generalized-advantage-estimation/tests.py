import numpy as np
from solution import gae

rng = np.random.default_rng(0)
REWARDS, VALUES = rng.normal(size=7), rng.normal(size=7)


def test_two_tokens_worked_out_by_hand():
    # Surprises: 1 + 0.5 * 4 - 2 = 1, and 3 + 0.5 * 6 - 4 = 2
    advantages, targets = gae(
        np.array([1.0, 3.0]), np.array([2.0, 4.0]), 6.0, gamma=0.5, lam=0.5
    )
    np.testing.assert_allclose(advantages, [1 + 0.25 * 2, 2])
    np.testing.assert_allclose(targets, [3.5, 6])


def test_the_sum_of_the_formula_gives_the_same():
    gamma, lam = 0.9, 0.7
    after = np.append(VALUES[1:], 0.3)
    delta = REWARDS + gamma * after - VALUES
    want = [
        sum((gamma * lam) ** (s - t) * delta[s] for s in range(t, 7)) for t in range(7)
    ]
    np.testing.assert_allclose(gae(REWARDS, VALUES, 0.3, gamma, lam)[0], want)


def test_with_lambda_zero_only_the_own_surprise_counts():
    after = np.append(VALUES[1:], 0.0)
    np.testing.assert_allclose(
        gae(REWARDS, VALUES, 0.0, 0.9, 0.0)[0], REWARDS + 0.9 * after - VALUES
    )


def test_with_lambda_one_it_is_the_real_reward_minus_the_expected():
    gamma = 0.8
    real = [
        sum(gamma ** (s - t) * REWARDS[s] for s in range(t, 7)) + gamma ** (7 - t) * 2.0
        for t in range(7)
    ]
    advantages, targets = gae(REWARDS, VALUES, 2.0, gamma, 1.0)
    np.testing.assert_allclose(advantages, real - VALUES)
    np.testing.assert_allclose(targets, real)


def test_perfect_predictions_leave_no_advantage():
    rewards = np.array([0.0, 0.0, 1.0])
    advantages, targets = gae(rewards, np.array([1.0, 1.0, 1.0]), 0.0, 1.0, 0.95)
    np.testing.assert_allclose(advantages, 0, atol=1e-12)
    np.testing.assert_allclose(targets, 1)


def test_a_cut_off_answer_counts_what_is_still_expected():
    ended, _ = gae(np.zeros(3), np.full(3, 0.5), 0.0, 1.0, 1.0)
    cut, _ = gae(np.zeros(3), np.full(3, 0.5), 0.5, 1.0, 1.0)
    np.testing.assert_allclose(ended, -0.5)
    np.testing.assert_allclose(cut, 0, atol=1e-12)


def test_whole_numbers_and_a_single_token_are_fine():
    advantages, targets = gae(np.array([1]), np.array([0]), 0.5, 1.0, 0.95)
    np.testing.assert_allclose((advantages, targets), [[1.5], [1.5]])


def test_a_very_long_text_takes_one_pass():
    advantages, _ = gae(np.zeros(200_000), np.ones(200_000), 0.0, 1.0, 1.0)
    np.testing.assert_allclose(advantages, -1.0)


def test_the_inputs_stay_as_they_were():
    rewards, values = REWARDS.copy(), VALUES.copy()
    gae(rewards, values, 0.0, 0.9, 0.9)
    np.testing.assert_array_equal(rewards, REWARDS)
    np.testing.assert_array_equal(values, VALUES)
