import numpy as np
import pytest
from solution import best_temperature, certainty, nll


def world(n=4000, classes=4, seed=0):
    """Scores whose softmax is exactly right, and labels drawn from it."""
    rng = np.random.default_rng(seed)
    scores = rng.normal(size=(n, classes)) * 1.5
    p = np.exp(scores) / np.exp(scores).sum(axis=1, keepdims=True)
    labels = (rng.random((n, 1)) > p.cumsum(axis=1)[:, :-1]).sum(axis=1)
    return scores, labels


def test_the_loss_of_two_examples_by_hand():
    scores = np.log(np.array([[0.5, 0.25, 0.25], [0.1, 0.1, 0.8]]))
    assert nll(scores, np.array([0, 1]), 1.0) == pytest.approx(
        -(np.log(0.5) + np.log(0.1)) / 2
    )


def test_the_temperature_divides_the_scores():
    scores, labels = world(50)
    assert nll(scores * 4, labels, 4.0) == pytest.approx(nll(scores, labels, 1.0))
    np.testing.assert_allclose(certainty(np.array([[2 * np.log(3), 0.0]]), 2.0), [0.75])


def test_scores_far_apart_do_not_overflow():
    scores = np.array([[1000.0, 0.0], [0.0, 1000.0]])
    assert nll(scores, np.array([0, 0]), 1.0) == pytest.approx(500.0)
    np.testing.assert_allclose(certainty(scores, 1.0), [1, 1])


def test_an_honest_model_needs_no_repair():
    scores, labels = world()
    assert best_temperature(scores, labels) == pytest.approx(1.0, abs=0.08)


def test_the_factor_on_the_scores_is_the_temperature():
    scores, labels = world()
    base = best_temperature(scores, labels)
    for factor in (0.2, 3.0, 8.0):
        assert best_temperature(scores * factor, labels) == pytest.approx(
            base * factor, rel=0.01
        )


def test_no_other_temperature_has_a_lower_loss():
    scores, labels = world(300, seed=3)
    T = best_temperature(scores * 2.5, labels)
    best = nll(scores * 2.5, labels, T)
    assert all(
        best <= nll(scores * 2.5, labels, other) + 1e-6
        for other in np.geomspace(0.05, 20, 400)
    )


def test_the_ends_of_the_range_are_the_limit():
    scores = np.array([[1.0, 0.0], [0.0, 1.0]])
    # Always right: the more certain, the better.
    # Always wrong: the less certain, the better.
    assert best_temperature(scores, np.array([0, 1])) == pytest.approx(0.05, rel=0.005)
    assert best_temperature(scores, np.array([1, 0])) == pytest.approx(20, rel=0.005)


def test_the_answers_and_the_scores_stay_the_same():
    scores, labels = world(200)
    before = scores.copy()
    best_temperature(scores, labels)
    np.testing.assert_array_equal(scores, before)
    assert certainty(scores, 5.0).shape == (200,)
