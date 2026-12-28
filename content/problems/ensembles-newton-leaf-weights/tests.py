import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
logistic_grad_hess = _module.logistic_grad_hess
leaf_weight = _module.leaf_weight
split_gain = _module.split_gain


def loss(y, f):
    return (
        np.logaddexp(0, f) - y * f
    )  # the logistic loss, in a form that holds for all scores


def test_both_derivatives_at_a_score_of_0():
    g, h = logistic_grad_hess(np.array([1, 0]), np.zeros(2))
    assert np.allclose(g, [-0.5, 0.5]) and np.allclose(h, [0.25, 0.25])


def test_both_agree_with_small_steps():
    rng = np.random.default_rng(0)
    y, f, e = rng.integers(0, 2, size=30), rng.normal(size=30) * 2, 1e-4
    g, h = logistic_grad_hess(y, f)
    assert np.allclose(g, (loss(y, f + e) - loss(y, f - e)) / (2 * e), atol=1e-6)
    assert np.allclose(
        h, (loss(y, f + e) - 2 * loss(y, f) + loss(y, f - e)) / e**2, atol=1e-5
    )


def test_large_scores_are_borne():
    with np.errstate(over="raise", invalid="raise", divide="raise"):
        g, h = logistic_grad_hess(
            np.array([1, 0, 1, 0]), np.array([-1000.0, -1000.0, 1000.0, 1000.0])
        )
    assert np.allclose(g, [-1, 0, 0, 1]) and np.allclose(h, 0)


def test_labels_other_than_0_and_1_are_an_error():
    with pytest.raises(ValueError):
        logistic_grad_hess(np.array([1, -1]), np.zeros(2))


def test_the_value_of_a_leaf():
    assert np.isclose(leaf_weight(-1.0, 1.0, lam=1.0), 0.5)
    assert np.isclose(leaf_weight(3.0, 2.0, lam=4.0), -0.5)


def test_it_is_the_lowest_point_of_the_parabola():
    G, H, lam = 1.7, 2.3, 0.6
    w = np.linspace(-3, 3, 60001)
    assert (
        abs(leaf_weight(G, H, lam) - w[np.argmin(G * w + (H + lam) * w**2 / 2)]) < 1e-3
    )


def test_what_a_question_is_worth():
    # (16 / 4 + 4 / 2 - 4 / 5) / 2 - 0.1, with 4 = 3 + 1, 2 = 1 + 1 and 5 = 4 + 1
    assert np.isclose(
        split_gain(-4.0, 3.0, 2.0, 1.0, lam=1.0, gamma=0.1), (4 + 2 - 0.8) / 2 - 0.1
    )


def test_the_two_sides_can_be_swapped():
    a, b = (1.5, 0.7), (-2.0, 1.1)
    assert np.isclose(split_gain(*a, *b, 0.5, 0.2), split_gain(*b, *a, 0.5, 0.2))


def test_it_is_what_the_parabolas_say():
    # The loss falls to -G^2 / (H + lam) / 2 at the best value of a leaf.
    def lowest(G, H, lam):
        w = leaf_weight(G, H, lam)
        return G * w + (H + lam) * w**2 / 2

    G_L, H_L, G_R, H_R, lam = -1.2, 0.8, 0.9, 1.4, 0.3
    want = (
        lowest(G_L + G_R, H_L + H_R, lam)
        - lowest(G_L, H_L, lam)
        - lowest(G_R, H_R, lam)
    )
    assert np.isclose(split_gain(G_L, H_L, G_R, H_R, lam, gamma=0.0), want)


def test_dividing_two_equal_halves_is_not_worth_it():
    assert split_gain(1.0, 1.0, 1.0, 1.0, lam=1.0, gamma=0.0) < 0


def test_a_penalty_of_0_or_less_is_an_error():
    for lam in (0.0, -1.0):
        with pytest.raises(ValueError):
            leaf_weight(1.0, 1.0, lam)
        with pytest.raises(ValueError):
            split_gain(1.0, 1.0, 1.0, 1.0, lam, 0.0)
