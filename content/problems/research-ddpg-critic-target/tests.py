import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
goals, actor_slope, ddpg_step = mod.goals, mod.actor_slope, mod.ddpg_step


def value(w, x, a):
    return w[0] * x * x + w[1] * x * a + w[2] * a * a


def test_the_goals_by_hand():
    # At x' = 2 the frozen actor steers by -1: 1 * 4 + 2 * (-2) + 3 * 1 = 3.
    # At x' = -1 by 0.5: 1 - 1 + 0.75.
    got = goals(
        np.array([1.0, 0.0]), np.array([2.0, -1.0]), np.array([1.0, 2.0, 3.0]), 0.5, 0.5
    )
    np.testing.assert_allclose(got, [2.5, 0.375])


def test_the_slope_of_the_actor_against_small_changes():
    rng, h = np.random.default_rng(0), 1e-5
    w, x, k = rng.normal(size=3), rng.normal(size=9), 0.7
    want = (value(w, x, -(k + h) * x).mean() - value(w, x, -(k - h) * x).mean()) / (
        2 * h
    )
    got = actor_slope(w, k, x)
    assert type(got) is float and got == pytest.approx(want, abs=1e-7)


def test_at_the_best_action_the_slope_is_zero():
    # -(a + 3x)^2 is largest at a = -3x.
    assert actor_slope(
        np.array([-9.0, -6.0, -1.0]), 3.0, np.array([1.0, -2.0, 0.5])
    ) == pytest.approx(0)
    assert (
        actor_slope(np.array([-9.0, -6.0, -1.0]), 2.0, np.array([1.0, -2.0, 0.5])) > 0
    )


def test_one_whole_step_in_the_right_order():
    rng = np.random.default_rng(1)
    x, a, r, y = rng.normal(size=(4, 6))
    w, k, wo, ko = rng.normal(size=3), 0.3, rng.normal(size=3), 0.9
    got = ddpg_step(w, k, wo, ko, (x, a, r, y), 0.1, 0.2, 0.9, 0.25)
    goal = [r[i] + 0.9 * value(wo, y[i], -ko * y[i]) for i in range(6)]
    slope = (
        sum(
            (value(w, x[i], a[i]) - goal[i])
            * np.array([x[i] ** 2, x[i] * a[i], a[i] ** 2])
            for i in range(6)
        )
        / 6
    )
    new = w - 0.1 * slope
    k_new = k + 0.2 * np.mean([(new[1] * v + 2 * new[2] * -k * v) * -v for v in x])
    np.testing.assert_allclose(got[0], new)
    assert got[1] == pytest.approx(k_new)
    np.testing.assert_allclose(got[2], 0.75 * wo + 0.25 * new)
    assert got[3] == pytest.approx(0.75 * ko + 0.25 * k_new)


def test_nothing_passed_in_is_changed():
    rng = np.random.default_rng(2)
    given = [rng.normal(size=3), rng.normal(size=3), *rng.normal(size=(4, 5))]
    kept = [g.copy() for g in given]
    ddpg_step(given[0], 0.1, given[1], 0.2, tuple(given[2:]), 0.1, 0.1, 0.9, 0.5)
    for a, b in zip(given, kept):
        np.testing.assert_array_equal(a, b)


def test_it_finds_the_best_rule_of_another_world():
    # x' = x + a, the reward -(x^2 + a^2), gamma 0.8.
    # The equation for the best rule, solved by going round.
    P = 1.0
    for _ in range(200):
        P = 1 + 0.8 * P - (0.8 * P) ** 2 / (1 + 0.8 * P)
    rng = np.random.default_rng(3)
    x, a = rng.uniform(-1, 1, size=(2, 500))
    data = np.array([x, a, -(x**2 + a**2), x + a])
    w, k, wo, ko = np.zeros(3), 0.0, np.zeros(3), 0.0
    for _ in range(4000):
        w, k, wo, ko = ddpg_step(w, k, wo, ko, tuple(data), 0.5, 0.1, 0.8, 0.05)
    assert k == pytest.approx(0.8 * P / (1 + 0.8 * P), abs=1e-3)
    np.testing.assert_allclose(w, [-1 - 0.8 * P, -1.6 * P, -1 - 0.8 * P], atol=1e-2)
