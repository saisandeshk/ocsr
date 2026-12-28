import numpy as np
import pytest
from solution import ppo_gradient, ppo_loss


def of(ratios, advantages, eps=0.2):
    old = np.linspace(-3, -1, len(ratios))
    return old + np.log(ratios), old, np.array(advantages, dtype=float), eps


def test_inside_the_limits_the_clip_does_nothing():
    assert ppo_loss(*of([1.0, 1.1, 0.9], [1.0, 2.0, -1.0])) == pytest.approx(
        -(1 + 2.2 - 0.9) / 3
    )


def test_the_loss_takes_the_more_careful_of_both():
    # 1.2 * 2 for the good one; the bad one that got likelier counts in full, 1.5 * -2
    assert ppo_loss(*of([1.5], [2.0])) == pytest.approx(-2.4)
    assert ppo_loss(*of([1.5], [-2.0])) == pytest.approx(3.0)
    assert ppo_loss(*of([0.5], [2.0])) == pytest.approx(-1.0)
    assert ppo_loss(*of([0.5], [-2.0])) == pytest.approx(1.6)


def test_a_good_answer_that_moved_far_enough_pulls_no_more():
    np.testing.assert_allclose(
        ppo_gradient(*of([1.3, 0.7], [1.0, -1.0])), [0, 0], atol=1e-12
    )


def test_an_answer_that_went_the_wrong_way_is_pulled_in_full():
    np.testing.assert_allclose(ppo_gradient(*of([0.5, 3.0], [2.0, -1.0])), [-0.5, 1.5])


def test_the_gradient_is_that_of_the_mean():
    one = ppo_gradient(*of([1.0], [1.0]))
    four = ppo_gradient(*of([1.0] * 4, [1.0] * 4))
    np.testing.assert_allclose(four, np.full(4, one[0] / 4))


def test_it_agrees_with_small_steps_of_the_loss():
    rng = np.random.default_rng(0)
    old = rng.normal(-2, 1, size=40)
    new, advantage = old + rng.normal(0, 0.4, size=40), rng.normal(size=40)
    for eps in (0.1, 0.3):
        want = np.empty(40)
        for i in range(40):
            up, down = new.copy(), new.copy()
            up[i] += 1e-6
            down[i] -= 1e-6
            want[i] = (
                ppo_loss(up, old, advantage, eps) - ppo_loss(down, old, advantage, eps)
            ) / 2e-6
        np.testing.assert_allclose(
            ppo_gradient(new, old, advantage, eps), want, atol=1e-6
        )


def test_an_advantage_of_zero_never_pulls():
    np.testing.assert_allclose(
        ppo_gradient(*of([0.1, 1.0, 9.0], [0.0, 0.0, 0.0])), 0, atol=1e-12
    )
    assert ppo_loss(*of([0.1, 1.0, 9.0], [0.0, 0.0, 0.0])) == pytest.approx(0.0)


def test_the_inputs_are_not_changed():
    new, old, advantage, _ = of([1.5, 0.5], [1.0, 1.0])
    kept = [a.copy() for a in (new, old, advantage)]
    ppo_gradient(new, old, advantage)
    for a, b in zip((new, old, advantage), kept):
        np.testing.assert_array_equal(a, b)
