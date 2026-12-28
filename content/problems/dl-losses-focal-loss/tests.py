import math

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
focal_loss, focal_gradient = _module.focal_loss, _module.focal_gradient


def score(p):
    """The score that gives "yes" the probability p."""
    return math.log(p / (1 - p))


def test_gamma_zero_is_the_usual_loss():
    logits = np.array([score(0.8), score(0.3)])
    assert np.isclose(
        focal_loss(logits, np.array([1, 0]), 0.0), -(math.log(0.8) + math.log(0.7)) / 2
    )


def test_solved_cases_count_a_hundredth():
    for label, p in ((1, 0.9), (0, 0.1)):
        args = np.array([score(p)]), np.array([label])
        assert np.isclose(focal_loss(*args, 2.0), 0.01 * -math.log(0.9))
        assert np.isclose(focal_loss(*args, 1.0), 0.1 * -math.log(0.9))


def test_the_mean_goes_over_all_cases():
    logits, labels = (
        np.array([[score(0.5), score(0.5)], [score(0.9), 100.0]]),
        np.array([[1, 0], [1, 1]]),
    )
    want = (2 * 0.25 * math.log(2) - 0.01 * math.log(0.9)) / 4
    got = focal_loss(logits, labels)
    assert np.isclose(got, want) and type(got) is float


def test_huge_scores_stay_exact():
    with np.errstate(all="raise", under="ignore"):
        for gamma in (0.0, 2.0):
            assert np.isclose(
                focal_loss(np.array([-1000.0, 1000.0]), np.array([1, 0]), gamma), 1000
            )
            assert focal_loss(np.array([1000.0, -1000.0]), np.array([1, 0]), gamma) == 0
            grad = focal_gradient(
                np.array([-1000.0, 1000.0, 1000.0, -1000.0]),
                np.array([1, 0, 1, 0]),
                gamma,
            )
            assert np.allclose(grad, [-0.25, 0.25, 0, 0])


def test_the_gradient_without_gamma_is_prediction_minus_truth():
    logits, labels = np.array([score(0.8), score(0.3), score(0.6)]), np.array([1, 0, 0])
    assert np.allclose(
        focal_gradient(logits, labels, 0.0), np.array([-0.2, 0.3, 0.6]) / 3
    )


def test_the_gradient_agrees_with_small_differences():
    rng = np.random.default_rng(0)
    logits, labels = rng.normal(0, 3, size=(3, 4)), rng.integers(2, size=(3, 4))
    for gamma in (0.5, 2.0, 5.0):
        grad = focal_gradient(logits, labels, gamma)
        assert grad.shape == (3, 4)
        for index in np.ndindex(3, 4):
            step = np.zeros((3, 4))
            step[index] = 1e-5
            slope = (
                focal_loss(logits + step, labels, gamma)
                - focal_loss(logits - step, labels, gamma)
            ) / 2e-5
            assert np.isclose(grad[index], slope, atol=1e-8)


def test_the_two_labels_mirror_each_other():
    z = np.linspace(-6, 6, 13)
    yes, no = np.ones(13), np.zeros(13)
    assert np.isclose(focal_loss(z, yes), focal_loss(-z, no))
    assert np.allclose(focal_gradient(z, yes), -focal_gradient(-z, no))


def test_what_is_passed_in_stays():
    logits, labels = np.array([1.0, -2.0]), np.array([1, 0])
    focal_loss(logits, labels)
    focal_gradient(logits, labels)
    assert np.array_equal(logits, [1, -2]) and np.array_equal(labels, [1, 0])
