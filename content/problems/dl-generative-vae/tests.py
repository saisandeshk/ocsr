import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
kl_to_normal, log_likelihood, elbo = mod.kl_to_normal, mod.log_likelihood, mod.elbo


def test_plain_noise_has_no_distance():
    assert np.allclose(kl_to_normal(np.zeros((2, 3)), np.zeros((2, 3))), [0, 0])


def test_the_distance_is_a_sum_for_each_example():
    # (4 + 1 - 1 - 0) / 2 = 2 for the mean 2, and (e - 1 - 1) / 2 for the variance e.
    mu, logvar = (
        np.array([[2.0, 0.0, 2.0], [0.0, 0.0, 0.0]]),
        np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 0.0]]),
    )
    assert np.allclose(kl_to_normal(mu, logvar), [4, math.e - 2])


def test_the_distance_as_an_integral():
    z = np.linspace(-12, 12, 40_001)
    density = lambda m, v: np.exp(-((z - m) ** 2) / (2 * v)) / np.sqrt(2 * np.pi * v)
    q, p = density(0.7, 0.3), density(0, 1)
    want = np.sum(q * (np.log(q + 1e-300) - np.log(p))) * (z[1] - z[0])
    assert np.allclose(
        kl_to_normal(np.array([[0.7]]), np.log([[0.3]])), want, atol=1e-6
    )


def test_the_likelihood_of_two_pixels():
    one = lambda gap, s: -(gap**2) / (2 * s * s) - math.log(s * math.sqrt(2 * math.pi))
    got = log_likelihood(np.array([[1.0, 2.0]]), np.array([[1.5, 0.0]]), 0.5)
    assert np.allclose(got, [one(0.5, 0.5) + one(2, 0.5)])


def test_the_likelihood_keeps_all_axes_but_the_last():
    x, x_hat = np.zeros((3, 2)), np.zeros((7, 3, 2))
    assert log_likelihood(x, x_hat, 1.0).shape == (7, 3)
    assert np.allclose(log_likelihood(x, x_hat, 1.0), -math.log(2 * math.pi))


def test_the_bound_by_hand_for_two_draws():
    x, mu, logvar = np.array([[1.0, 0.0]]), np.array([[1.0]]), np.log([[4.0]])
    eps = np.array([[[0.5]], [[-0.5]]])  # z = 2 and 0
    decode = lambda z: np.concatenate([z, 0 * z], axis=-1)
    want = -0.5 - math.log(2 * math.pi) - 0.5 * (1 + 4 - 1 - math.log(4))
    assert np.allclose(elbo(x, mu, logvar, decode, 1.0, eps), [want])


def test_the_bound_never_exceeds_the_truth_and_can_reach_it():
    rng = np.random.default_rng(0)
    w, sigma = (
        np.array([[1.5, -0.5, 2.0], [0.3, 1.0, 0.0]]),
        0.7,
    )  # two numbers to three pixels
    x = np.array([[1.0, -1.0, 0.5]])
    cov = w.T @ w + sigma**2 * np.eye(3)
    truth = -0.5 * (
        x[0] @ np.linalg.solve(cov, x[0]) + np.linalg.slogdet(2 * np.pi * cov)[1]
    )
    eps = rng.normal(size=(40_000, 1, 2))
    for _ in range(5):
        got = elbo(
            x,
            rng.normal(size=(1, 2)),
            rng.normal(size=(1, 2)),
            lambda z: z @ w,
            sigma,
            eps,
        )
        assert got.shape == (1,) and got[0] < truth
    # With one number z, the encoder can be exact.
    v = w[:1]
    spread = 1 / (1 + (v @ v.T)[0, 0] / sigma**2)
    mean = spread * (v @ x[0])[0] / sigma**2
    cov = v.T @ v + sigma**2 * np.eye(3)
    truth = -0.5 * (
        x[0] @ np.linalg.solve(cov, x[0]) + np.linalg.slogdet(2 * np.pi * cov)[1]
    )
    got = elbo(
        x,
        np.array([[mean]]),
        np.log([[spread]]),
        lambda z: z @ v,
        sigma,
        rng.normal(size=(100_000, 1, 1)),
    )
    assert np.isclose(got[0], truth, atol=0.01)


def test_every_example_has_its_own_bound():
    rng = np.random.default_rng(1)
    x, mu, logvar, eps = (
        rng.normal(size=(4, 3)),
        rng.normal(size=(4, 2)),
        rng.normal(size=(4, 2)),
        rng.normal(size=(5, 4, 2)),
    )
    w = rng.normal(size=(2, 3))
    got = elbo(x, mu, logvar, lambda z: z @ w, 0.8, eps)
    each = [
        elbo(
            x[i : i + 1],
            mu[i : i + 1],
            logvar[i : i + 1],
            lambda z: z @ w,
            0.8,
            eps[:, i : i + 1],
        )[0]
        for i in range(4)
    ]
    assert got.shape == (4,) and np.allclose(got, each)


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(2)
    x, mu, logvar, eps = (
        rng.normal(size=(2, 1)),
        rng.normal(size=(2, 1)),
        rng.normal(size=(2, 1)),
        rng.normal(size=(3, 2, 1)),
    )
    before = [v.copy() for v in (x, mu, logvar, eps)]
    elbo(x, mu, logvar, lambda z: z, 1.0, eps)
    assert all(np.array_equal(a, b) for a, b in zip((x, mu, logvar, eps), before))
