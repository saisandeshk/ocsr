import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
log_loss, skill = mod.log_loss, mod.skill


def test_a_coin_costs_the_logarithm_of_two():
    assert math.isclose(log_loss(np.array([0, 1, 1]), np.full(3, 0.5)), math.log(2))


def test_the_probability_of_what_happened_counts():
    got = log_loss(np.array([1, 0]), np.array([0.8, 0.8]))
    assert math.isclose(got, -(math.log(0.8) + math.log(0.2)) / 2)


def test_sure_and_right_costs_nothing():
    got = log_loss(np.array([1, 0]), np.array([1.0, 0.0]))
    assert 0 <= got < 1e-12


def test_sure_and_wrong_stays_finite():
    assert math.isclose(
        log_loss(np.array([1, 0]), np.array([0.0, 1.0])), -math.log(1e-15), rel_tol=1e-3
    )
    assert math.isclose(
        log_loss(np.array([1]), np.array([0.0]), eps=0.01), -math.log(0.01)
    )


def test_it_agrees_with_a_loop():
    rng = np.random.default_rng(0)
    y, p = rng.integers(0, 2, 40), rng.random(40)
    want = -sum(math.log(q if t else 1 - q) for t, q in zip(y, p)) / 40
    assert math.isclose(log_loss(y, p), want)


def test_the_true_share_is_the_best_constant():
    y = np.array([1] * 30 + [0] * 70)
    says = np.linspace(0.05, 0.95, 19)
    losses = [log_loss(y, np.full(100, p)) for p in says]
    assert math.isclose(says[int(np.argmin(losses))], 0.3)


def test_knowing_only_the_share_is_no_skill():
    y = np.array([1, 0, 0, 0, 1])
    assert math.isclose(skill(y, np.full(5, 0.4)), 0, abs_tol=1e-12)


def test_skill_goes_from_perfect_to_worse_than_nothing():
    y = np.array([1, 0, 0, 0])
    assert math.isclose(skill(y, y.astype(float)), 1)
    assert 0 < skill(y, np.array([0.6, 0.2, 0.2, 0.2])) < 1
    assert skill(y, np.array([0.1, 0.9, 0.5, 0.5])) < 0


def test_the_inputs_are_not_changed():
    y, p = np.array([1, 0]), np.array([0.0, 1.0])
    log_loss(y, p)
    skill(y, p)
    assert y.tolist() == [1, 0] and p.tolist() == [0.0, 1.0]
