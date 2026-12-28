import math

import numpy as np
import pytest
from solution import careful_gradient, careful_loss, content_at


def test_without_doubt_it_is_the_usual_loss():
    m = np.array([0.0, np.log(3)])
    assert careful_loss(m, 0.0) == pytest.approx((np.log(2) - np.log(0.75)) / 2)


def test_doubt_mixes_both_possible_votes():
    # sigma is 0.75: -0.8 ln 0.75 - 0.2 ln 0.25
    assert careful_loss(np.array([np.log(3)]), 0.2) == pytest.approx(
        -0.8 * np.log(0.75) - 0.2 * np.log(0.25)
    )


def test_the_gradient_agrees_with_small_steps():
    m = np.random.default_rng(0).normal(0, 3, size=7)
    for eps in (0.0, 0.1, 0.4):
        want = [
            (careful_loss(m + d, eps) - careful_loss(m - d, eps)) / 2e-6
            for d in 1e-6 * np.eye(7)
        ]
        np.testing.assert_allclose(careful_gradient(m, eps), want, atol=1e-8)


def test_an_equal_pair_is_pulled_with_the_certainty_that_is_left():
    np.testing.assert_allclose(careful_gradient(np.zeros(4), 0.1), (0.5 - 0.9) / 4)


def test_the_pull_turns_around_at_the_best_margin():
    for eps in (0.05, 0.2, 0.45):
        best = content_at(eps)
        assert careful_gradient(np.array([best]), eps)[0] == pytest.approx(
            0.0, abs=1e-12
        )
        assert (
            careful_gradient(np.array([best + 0.5]), eps)[0]
            > 0
            > careful_gradient(np.array([best - 0.5]), eps)[0]
        )


def test_the_best_margin_is_the_logarithm_of_the_odds():
    assert content_at(0.1) == pytest.approx(math.log(9))
    assert content_at(0.0) == math.inf


def test_no_margin_has_a_lower_loss():
    lowest = careful_loss(np.array([content_at(0.2)]), 0.2)
    assert all(
        careful_loss(np.array([m]), 0.2) >= lowest - 1e-12
        for m in np.linspace(-5, 9, 200)
    )
    assert lowest == pytest.approx(-0.8 * math.log(0.8) - 0.2 * math.log(0.2))


def test_margins_in_the_thousands_are_no_problem():
    m = np.array([1000.0, -1000.0])
    assert careful_loss(m, 0.1) == pytest.approx((0.1 * 1000 + 0.9 * 1000) / 2)
    np.testing.assert_allclose(careful_gradient(m, 0.1), [0.05, -0.45])


def test_the_margins_are_not_changed():
    m = np.array([1.0, -2.0])
    careful_gradient(m, 0.3)
    assert m.tolist() == [1.0, -2.0]
