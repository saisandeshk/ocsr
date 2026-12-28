import numpy as np
import pytest
from solution import adjust, balance_loss, even_out

rng = np.random.default_rng(0)


def test_an_even_load_has_the_loss_one():
    assert balance_loss(
        np.full((8, 4), 0.25), np.array([0, 1, 2, 3] * 2)
    ) == pytest.approx(1.0)


def test_one_expert_for_everything_costs_the_most():
    probs = np.zeros((6, 3))
    probs[:, 1] = 1.0
    assert balance_loss(probs, np.full(6, 1)) == pytest.approx(3.0)


def test_the_loss_joins_counts_and_probabilities():
    probs = np.array([[0.7, 0.2, 0.1], [0.5, 0.4, 0.1]])
    # Both words go to expert 0: 3 * (1.0 * 0.6)
    assert balance_loss(probs, np.array([0, 0])) == pytest.approx(1.8)
    # One each to 0 and 1, and none to 2
    assert balance_loss(probs, np.array([0, 1])) == pytest.approx(
        3 * (0.5 * 0.6 + 0.5 * 0.3)
    )


def test_the_busy_ones_go_down_and_the_idle_ones_up():
    got = adjust(np.array([1.0, 0.0, 0.0, -1.0]), np.array([10, 4, 2, 0]), 0.5)
    np.testing.assert_allclose(got, [0.5, 0.0, 0.5, -0.5])


def test_loads_that_cannot_be_even_are_compared_exactly():
    # The mean is 10 / 3
    np.testing.assert_allclose(
        adjust(np.zeros(3), np.array([4, 3, 3]), 1.0), [-1, 1, 1]
    )


def test_the_shares_become_even():
    scores = rng.normal(size=(5000, 5)) + np.array([3.0, 0.0, 1.0, -2.0, 0.5])
    bias, shares = even_out(scores, 0.02, 400)
    assert shares.shape == (400, 5)
    assert shares[0].max() > 0.7
    np.testing.assert_allclose(shares[-1], 0.2, atol=0.03)
    np.testing.assert_allclose(shares.sum(axis=1), 1)


def test_the_first_round_is_the_router_alone():
    scores = np.array([[1.0, 2.0], [3.0, 0.0], [5.0, 4.0]])
    bias, shares = even_out(scores, 0.1, 1)
    np.testing.assert_allclose(shares, [[2 / 3, 1 / 3]])
    np.testing.assert_allclose(bias, [-0.1, 0.1])


def test_the_scores_are_not_changed():
    scores, start = rng.normal(size=(10, 3)), np.zeros(3)
    before = scores.copy()
    even_out(scores, 0.5, 4)
    adjust(start, np.array([1, 2, 3]), 1.0)
    np.testing.assert_array_equal(scores, before)
    np.testing.assert_array_equal(start, 0)
