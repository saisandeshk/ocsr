import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
through_the_draw, by_score = mod.through_the_draw, mod.by_score


def test_through_the_draw_by_hand():
    # sigma = 2, z = 1 + 2 * (1, -1) = (3, -1), slopes 2z = (6, -2).
    d_mu, d_logvar = through_the_draw(
        lambda z: 2 * z, 1.0, math.log(4), np.array([1.0, -1.0])
    )
    assert np.isclose(d_mu, 2) and np.isclose(d_logvar, (6 * 1 + -2 * -1) / 2)


def test_by_score_by_hand():
    # sigma = 2, z = (5, -1), values z^2 = (25, 1).
    d_mu, d_logvar = by_score(lambda z: z**2, 1.0, math.log(4), np.array([2.0, -1.0]))
    assert np.isclose(d_mu, (25 * 1 + 1 * -0.5) / 2) and np.isclose(
        d_logvar, (25 * 1.5 + 0) / 2
    )


def test_both_are_right_on_average():
    # E[z^3] = mu^3 + 3 mu s^2. Slopes: 3 mu^2 + 3 s^2, and 3 mu s^2 for logvar.
    mu, var = 0.8, 0.5
    want = 3 * mu**2 + 3 * var, 3 * mu * var
    eps = np.random.default_rng(0).normal(size=1_000_000)
    assert np.allclose(
        through_the_draw(lambda z: 3 * z**2, mu, math.log(var), eps), want, atol=0.02
    )
    assert np.allclose(
        by_score(lambda z: z**3, mu, math.log(var), eps), want, atol=0.03
    )


def test_the_first_is_the_slope_of_the_mean_for_these_very_draws():
    eps = np.random.default_rng(1).normal(size=(4, 6))
    loss = lambda mu, logvar: np.sin(mu + np.exp(logvar / 2) * eps).mean(axis=-1)
    h = 1e-6
    d_mu, d_logvar = through_the_draw(np.cos, 0.3, -0.7, eps)
    assert d_mu.shape == d_logvar.shape == (4,)
    assert np.allclose(
        d_mu, (loss(0.3 + h, -0.7) - loss(0.3 - h, -0.7)) / (2 * h), atol=1e-7
    )
    assert np.allclose(
        d_logvar, (loss(0.3, -0.7 + h) - loss(0.3, -0.7 - h)) / (2 * h), atol=1e-7
    )


def test_the_draws_lie_along_the_last_axis():
    eps = np.random.default_rng(2).normal(size=(3, 2, 5))
    for way, h in ((through_the_draw, np.cos), (by_score, np.sin)):
        got = way(h, 0.1, 0.4, eps)
        for i in range(3):
            for j in range(2):
                assert np.allclose([g[i, j] for g in got], way(h, 0.1, 0.4, eps[i, j]))


def test_a_constant_in_the_loss_disturbs_only_the_second():
    eps = np.random.default_rng(3).normal(size=(2000, 20))
    plain, lifted = (
        by_score(lambda z: z**2 + c, 0.0, 0.0, eps)[0].std() for c in (0, 100)
    )
    assert lifted > 10 * plain
    assert through_the_draw(lambda z: 2 * z, 0.0, 0.0, eps)[0].std() < plain


def test_a_loss_with_a_step_works_with_the_second():
    # P(z > 0) for a mean of 0 grows with the density there, 1 / sqrt(2 pi).
    eps = np.random.default_rng(4).normal(size=400_000)
    d_mu, d_logvar = by_score(lambda z: (z > 0).astype(float), 0.0, 0.0, eps)
    assert np.isclose(d_mu, 1 / math.sqrt(2 * math.pi), atol=0.01) and np.isclose(
        d_logvar, 0, atol=0.01
    )


def test_the_draws_stay_as_they_were():
    eps = np.random.default_rng(5).normal(size=7)
    before = eps.copy()
    through_the_draw(np.cos, 1.0, 1.0, eps)
    by_score(np.sin, 1.0, 1.0, eps)
    assert np.array_equal(eps, before)
