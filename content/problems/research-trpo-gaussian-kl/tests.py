import numpy as np
import pytest
from solution import kl, plain_step, trusted_step

rng = np.random.default_rng(0)
GRAD, SIGMA = rng.normal(size=5), np.exp(rng.normal(size=5))


def test_equal_distributions_have_no_divergence():
    mu = rng.normal(size=5)
    assert kl(mu, SIGMA, mu, SIGMA) == pytest.approx(0.0, abs=1e-12)


def test_a_move_by_one_sigma_costs_a_half():
    assert kl(
        np.array([3.0]), np.array([2.0]), np.array([1.0]), np.array([2.0])
    ) == pytest.approx(0.5)


def test_a_change_of_the_spread_is_not_symmetric():
    one, two = np.array([1.0]), np.array([2.0])
    zero = np.zeros(1)
    assert kl(zero, two, zero, one) == pytest.approx(-np.log(2) + 2 - 0.5)
    assert kl(zero, one, zero, two) == pytest.approx(np.log(2) + 1 / 8 - 0.5)


def test_the_divergence_agrees_with_an_average_over_many_draws():
    new, old = (
        (np.array([0.3, -1.0]), np.array([0.5, 1.5])),
        (np.array([0.0, 0.2]), np.array([0.8, 1.0])),
    )
    x = rng.normal(*new, size=(400_000, 2))
    log = lambda x, mu, s: (-(((x - mu) / s) ** 2) / 2 - np.log(s)).sum(axis=1)
    assert kl(*new, *old) == pytest.approx(
        np.mean(log(x, *new) - log(x, *old)), abs=0.02
    )


def test_both_steps_use_up_the_limit():
    for step in (trusted_step, plain_step):
        for limit in (1e-4, 0.01, 2.0):
            assert kl(
                step(GRAD, SIGMA, limit), SIGMA, np.zeros(5), SIGMA
            ) == pytest.approx(limit)


def test_the_plain_step_keeps_the_direction_of_the_gradient():
    step = plain_step(GRAD, SIGMA, 0.1)
    np.testing.assert_allclose(step / np.linalg.norm(step), GRAD / np.linalg.norm(GRAD))


def test_the_trusted_step_goes_further_where_there_is_more_scatter():
    step = trusted_step(np.array([1.0, 1.0]), np.array([1.0, 0.1]), 0.5)
    np.testing.assert_allclose(step[0] / step[1], 100)


def test_no_other_step_within_the_limit_gains_more():
    best = GRAD @ trusted_step(GRAD, SIGMA, 0.05)
    assert best > GRAD @ plain_step(GRAD, SIGMA, 0.05)
    for _ in range(300):
        assert GRAD @ plain_step(rng.normal(size=5), SIGMA, 0.05) < best


def test_the_unit_of_an_angle_does_not_matter():
    turn = 180 / np.pi
    np.testing.assert_allclose(
        trusted_step(GRAD / turn, SIGMA * turn, 0.1),
        turn * trusted_step(GRAD, SIGMA, 0.1),
    )


def test_without_a_gradient_nothing_moves():
    for step in (trusted_step, plain_step):
        np.testing.assert_array_equal(step(np.zeros(3), np.ones(3), 0.1), np.zeros(3))
