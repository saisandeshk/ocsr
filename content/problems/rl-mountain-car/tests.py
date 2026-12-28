import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
steps_to_goal, swing, shaped = mod.steps_to_goal, mod.swing, mod.shaped


def test_full_power_to_the_right_is_not_enough():
    assert (
        steps_to_goal(lambda x, v: 1, 3000) is None
        and steps_to_goal(lambda x, v: 0, 100) is None
    )


def test_the_swing_gets_there():
    n = steps_to_goal(swing, 1000)
    assert (
        n == 124
        and steps_to_goal(swing, 124) == 124
        and steps_to_goal(swing, 123) is None
    )


def test_the_swing_pushes_along():
    assert swing(0.3, 0.01) == 1 and swing(0.3, -0.01) == -1 and swing(-0.5, 0.0) == 1


def test_the_policy_is_asked_once_before_each_step():
    seen = []

    def policy(x, v):
        seen.append((x, v))
        return swing(x, v)

    assert (
        len(seen) == 0
        and steps_to_goal(policy, 1000) == len(seen)
        and seen[0] == (-0.5, 0.0)
    )
    x, v = -0.5, 0.0
    for place in seen:
        assert place == (x, v)
        x, v = mod.move(x, v, swing(x, v))
    assert x >= 0.5


def test_the_hint_is_the_change_of_the_potential():
    got = shaped(np.array([0.0, 1.0]), np.array([2.0, 10.0, 4.0]), 0.5)
    assert got == pytest.approx([0 + 5 - 2, 1 + 2 - 10])


def test_only_the_first_and_the_last_potential_remain():
    rng = np.random.default_rng(1)
    r, phi, gamma = rng.normal(size=30), rng.normal(size=31), 0.97
    w = gamma ** np.arange(30)
    assert shaped(r, phi, gamma) @ w == pytest.approx(
        r @ w + gamma**30 * phi[-1] - phi[0]
    )


def test_a_circle_brings_nothing():
    phi = np.array([3.0, 7.0, 1.0, 3.0])
    assert shaped(np.zeros(3), phi, 1.0).sum() == pytest.approx(0)
