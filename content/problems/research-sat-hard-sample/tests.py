import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
draw_places, exact_gradient, hard_gradient = (
    _module.draw_places,
    _module.exact_gradient,
    _module.hard_gradient,
)

SCORES = np.array([0.5, 0.0, -0.5, 0.2, -3.0])


def shares(scores):
    e = [math.exp(s) for s in scores]
    return np.array(e) / sum(e)


def test_the_places_follow_their_probabilities():
    got = draw_places(SCORES, 40_000, np.random.default_rng(0))
    assert got.shape == (40_000,) and np.issubdtype(got.dtype, np.integer)
    assert np.allclose(
        np.bincount(got, minlength=5) / 40_000, shares(SCORES), atol=0.01
    )
    assert np.array_equal(
        got, np.random.default_rng(0).choice(5, size=40_000, p=shares(SCORES))
    )


def test_the_exact_gradient_agrees_with_small_differences():
    rewards = np.array([1.0, -2.0, 0.5, 3.0, 10.0])
    got = exact_gradient(SCORES, rewards)
    for j in range(5):
        step = np.eye(5)[j] * 1e-6
        slope = (
            shares(SCORES + step) @ rewards - shares(SCORES - step) @ rewards
        ) / 2e-6
        assert np.isclose(got[j], slope, atol=1e-7)


def test_one_look_by_hand():
    # Two places with the probabilities 3/4 and 1/4, a look at the second one,
    # and 5 - 1 = 4 to gain.
    got = hard_gradient(
        np.array([math.log(3), 0.0]), np.array([1]), np.array([5.0]), baseline=1.0
    )
    assert np.allclose(got, [-3, 3])


def test_several_looks_are_averaged_also_at_the_same_place():
    places, rewards = np.array([2, 0, 2, 4]), np.array([1.0, 7.0, -2.0, 0.5])
    alpha = shares(SCORES)
    want = np.mean(
        [(r - 0.3) * (np.eye(5)[i] - alpha) for i, r in zip(places, rewards)], axis=0
    )
    got = hard_gradient(SCORES, places, rewards, 0.3)
    assert got.shape == (5,) and np.allclose(got, want)


def test_on_average_the_estimate_is_exact_for_every_baseline():
    # Each place once, weighted by its probability, in place of many draws.
    rewards, alpha = np.array([10.0, 11.0, 9.0, 12.0, 0.0]), shares(SCORES)
    for b in (0.0, 10.0, -500.0):
        mean = sum(
            a * hard_gradient(SCORES, np.array([i]), rewards[[i]], b)
            for i, a in enumerate(alpha)
        )
        assert np.allclose(mean, exact_gradient(SCORES, rewards))


def test_the_baseline_calms_a_single_look():
    rewards, alpha = np.array([10.0, 11.0, 9.0, 12.0, 10.0]), shares(SCORES)
    exact, off = exact_gradient(SCORES, rewards), []
    for b in (0.0, alpha @ rewards):
        looks = [
            hard_gradient(SCORES, np.array([i]), rewards[[i]], b) for i in range(5)
        ]
        off.append(
            math.sqrt(sum(a * ((g - exact) ** 2).sum() for a, g in zip(alpha, looks)))
        )
    assert off[0] > 8 * off[1]


def test_climbing_finds_the_best_place():
    scores, rng = np.zeros(4), np.random.default_rng(1)
    rewards = np.array([0.1, 0.9, 0.3, 0.2])
    for _ in range(300):
        places = draw_places(scores, 10, rng)
        scores = scores + 2.0 * hard_gradient(
            scores, places, rewards[places], rewards[places].mean()
        )
    assert shares(scores)[1] > 0.95


def test_large_scores_and_unchanged_input():
    scores, places, rewards = (
        np.array([1000.0, 0.0, 1000.0]),
        np.array([0, 2]),
        np.array([1.0, 3.0]),
    )
    with np.errstate(over="raise", invalid="raise"):
        assert np.allclose(
            exact_gradient(scores, np.array([1.0, 9.0, 3.0])), [-0.5, 0, 0.5]
        )
        assert np.allclose(hard_gradient(scores, places, rewards), [-0.5, 0, 0.5])
    assert (
        scores.tolist() == [1000, 0, 1000]
        and places.tolist() == [0, 2]
        and rewards.tolist() == [1, 3]
    )
