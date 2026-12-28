import math
import warnings

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
noise_loss, best_predictor = mod.noise_loss, mod.best_predictor

BARS = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))


def test_the_network_sees_the_noisy_batch():
    seen = []
    x0, noise = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[1.0, 0.0], [0.0, -1.0]])

    def predict(x, t):
        seen.append((x, t))
        return np.zeros_like(x)

    # The mean of 1, 0, 0, 1.
    got = noise_loss(predict, x0, 1, np.array([0.9, 0.36]), noise)
    assert got == 0.5 and type(got) is float
    assert (
        len(seen) == 1
        and seen[0][1] == 1
        and np.allclose(seen[0][0], 0.6 * x0 + 0.8 * noise)
    )


def test_the_loss_is_a_mean_over_all_numbers():
    x0, noise = np.zeros((3, 4)), np.ones((3, 4))
    assert np.isclose(
        noise_loss(lambda x, t: np.full(x.shape, 3.0), x0, 0, np.array([0.5]), noise),
        4.0,
    )


def test_with_one_picture_the_noise_is_known():
    rng = np.random.default_rng(0)
    data, noise = np.array([[2.0, -1.0, 0.5]]), rng.normal(size=(6, 3))
    for t in (0, 400, 999):
        assert (
            noise_loss(
                best_predictor(data, BARS), np.repeat(data, 6, axis=0), t, BARS, noise
            )
            < 1e-15
        )


def test_halfway_between_two_points_the_guess_is_their_mean():
    data = np.array([[1.0], [5.0]])
    bars = np.array([0.25])
    # x = 0.5 * 3: both points fit equally well, so the noise seems to be 0.
    assert np.allclose(best_predictor(data, bars)(np.array([[1.5]]), 0), 0)


def test_the_closer_point_weighs_more():
    data, bars, x = np.array([[0.0], [2.0]]), np.array([0.5]), 1.0
    s = [-((x - math.sqrt(0.5) * d) ** 2) / (2 * 0.5) for d in (0.0, 2.0)]
    guess = 2 * math.exp(s[1]) / (math.exp(s[0]) + math.exp(s[1]))
    want = (x - math.sqrt(0.5) * guess) / math.sqrt(0.5)
    assert np.allclose(best_predictor(data, bars)(np.array([[x]]), 0), want)


def test_a_batch_gives_the_same_as_one_by_one():
    rng = np.random.default_rng(1)
    predict = best_predictor(rng.normal(size=(5, 3)), BARS)
    x = rng.normal(size=(7, 3))
    got = predict(x, 300)
    assert got.shape == (7, 3) and np.allclose(
        got, np.concatenate([predict(row[None], 300) for row in x])
    )


def test_far_away_from_all_points_nothing_breaks():
    data = np.array([[0.0, 0.0], [100.0, 0.0]])
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        got = best_predictor(data, BARS)(np.array([[60.0, 0.0], [-500.0, 3.0]]), 0)
    # The nearest point is the only one that counts.
    a, n = math.sqrt(BARS[0]), math.sqrt(1 - BARS[0])
    assert np.allclose(got, [[(60 - a * 100) / n, 0], [-500 / n, 3 / n]])


def test_no_other_guess_has_a_lower_loss():
    rng = np.random.default_rng(2)
    data = np.array([[-1.0], [0.5], [2.0]])
    x0, noise = data[rng.integers(3, size=40_000)], rng.normal(size=(40_000, 1))
    best = best_predictor(data, BARS)
    floor = noise_loss(best, x0, 300, BARS, noise)
    assert 0.1 < floor < 1
    others = [
        lambda x, t: best(x, t) * 0.9,
        lambda x, t: best(x, t) + 0.1,
        lambda x, t: best(x, t + 40),
        lambda x, t: x,
    ]
    assert all(noise_loss(p, x0, 300, BARS, noise) > floor for p in others)


def test_pictures_and_noise_stay_as_they_were():
    rng = np.random.default_rng(3)
    data, x0, noise = (
        rng.normal(size=(4, 2)),
        rng.normal(size=(5, 2)),
        rng.normal(size=(5, 2)),
    )
    before = [v.copy() for v in (data, x0, noise)]
    noise_loss(best_predictor(data, BARS), x0, 50, BARS, noise)
    assert all(np.array_equal(a, b) for a, b in zip((data, x0, noise), before))
