import numpy as np
import pytest
from solution import dpo_gradient, log_policy, train

rng = np.random.default_rng(0)
FEATURES, W, W_REF = rng.normal(size=(6, 4)), rng.normal(size=4), rng.normal(size=4)
PAIRS = [(0, 3), (5, 1), (0, 2)]


def loss(w, beta, pairs=PAIRS):
    change = log_policy(w, FEATURES) - log_policy(W_REF, FEATURES)
    return np.mean(
        [np.log1p(np.exp(-beta * (change[c] - change[r]))) for c, r in pairs]
    )


def test_the_log_probabilities_belong_to_a_softmax():
    p = np.exp(
        log_policy(np.array([1.0, 0.0]), np.array([[0.0, 5.0], [np.log(3), 1.0]]))
    )
    np.testing.assert_allclose(p, [0.25, 0.75])


def test_large_scores_do_not_overflow():
    logp = log_policy(np.array([1000.0]), np.array([[1.0], [0.0], [-1.0]]))
    np.testing.assert_allclose(logp, [0, -1000, -2000])


def test_at_the_start_each_pair_pulls_with_half_of_beta():
    g = dpo_gradient(W_REF, W_REF, FEATURES, [(2, 4)], beta=0.4)
    np.testing.assert_allclose(g, -0.2 * (FEATURES[2] - FEATURES[4]))


def test_the_gradient_agrees_with_small_steps_of_the_loss():
    for beta in (0.1, 1.0, 5.0):
        want = [
            (loss(W + d, beta) - loss(W - d, beta)) / 2e-6 for d in 1e-6 * np.eye(4)
        ]
        np.testing.assert_allclose(
            dpo_gradient(W, W_REF, FEATURES, PAIRS, beta), want, atol=1e-6
        )


def test_a_pair_that_is_won_clearly_pulls_no_more():
    far = W_REF + 1000 * (FEATURES[0] - FEATURES[3])
    g = dpo_gradient(far, W_REF, FEATURES, [(0, 3)], beta=1.0)
    np.testing.assert_allclose(g, 0, atol=1e-12)


def test_two_steps_are_two_steps():
    w = W_REF
    for _ in range(2):
        w = w - 0.5 * dpo_gradient(w, W_REF, FEATURES, PAIRS, beta=2.0)
    got = train(W_REF, FEATURES, PAIRS, beta=2.0, lr=0.5, steps=2)
    np.testing.assert_allclose(got, w)


def test_training_widens_the_distance_of_every_pair():
    w = train(W_REF, FEATURES, PAIRS, beta=0.5, lr=0.5, steps=300)
    change = log_policy(w, FEATURES) - log_policy(W_REF, FEATURES)
    assert all(change[c] > change[r] for c, r in PAIRS)
    assert loss(w, 0.5) < 0.5 * np.log(2)


def test_with_a_score_for_each_answer_the_chosen_one_gains():
    start = np.array([0.5, 0.0, 1.0])
    after = train(start, np.eye(3), [(0, 1)], beta=1.0, lr=0.5, steps=100)
    assert log_policy(after, np.eye(3))[0] > log_policy(start, np.eye(3))[0]


def test_with_shared_features_a_third_answer_can_take_over():
    features = np.array([[3.0, 0.2, 0.0], [3.0, 0.0, 0.0], [0.0, 1.0, 1.0]])
    start = np.array([1.0, 0.0, 0.0])
    after = train(start, features, [(0, 1)], beta=1.0, lr=5.0, steps=2000)
    before, now = (
        np.exp(log_policy(start, features)),
        np.exp(log_policy(after, features)),
    )
    assert now[0] < before[0]
    assert now[2] > 0.9


def test_no_steps_give_the_reference_and_nothing_changes():
    w_ref = W_REF.copy()
    w = train(w_ref, FEATURES, PAIRS, 0.1, 1.0, 0)
    np.testing.assert_array_equal(w, W_REF)
    train(w_ref, FEATURES, PAIRS, 0.1, 1.0, 5)
    np.testing.assert_array_equal(w_ref, W_REF)
