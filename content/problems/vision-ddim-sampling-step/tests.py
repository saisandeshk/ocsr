import numpy as np

from _load import load_solution

mod = load_solution(__file__)
ddim_step, ddim_sample = mod.ddim_step, mod.ddim_sample

BARS = np.cumprod(1 - np.linspace(0.0001, 0.02, 1000))


def test_a_step_by_hand():
    # Level 1 has 0.36: the clean guess is (1 - 0.8 * 0.5) / 0.6 = 1. Level 0 has 0.64.
    got = ddim_step(np.array([1.0]), np.array([0.5]), 1, 0, np.array([0.64, 0.36]))
    assert np.allclose(got, 0.8 * 1 + 0.6 * 0.5)


def test_minus_one_is_the_clean_picture():
    got = ddim_step(np.array([1.0]), np.array([0.5]), 1, -1, np.array([0.64, 0.36]))
    assert np.allclose(got, 1.0)


def test_with_the_true_noise_every_level_is_reached_exactly():
    rng = np.random.default_rng(0)
    clean, noise = rng.normal(size=(2, 3, 4)), rng.normal(size=(2, 3, 4))
    at = lambda t: np.sqrt(BARS[t]) * clean + np.sqrt(1 - BARS[t]) * noise
    assert np.allclose(ddim_step(at(900), noise, 900, 17, BARS), at(17))
    assert np.allclose(ddim_step(at(17), noise, 17, 900, BARS), at(900))
    assert np.allclose(ddim_step(at(400), noise, 400, -1, BARS), clean)


def levels_of(steps, bars):
    seen = []
    ddim_sample(
        lambda x, t: seen.append(t) or np.zeros_like(x), np.ones((2, 2)), steps, bars
    )
    return seen


def test_the_levels_lie_at_equal_distances():
    assert levels_of(5, BARS) == [999, 749, 500, 250, 0]
    assert levels_of(1, BARS) == [999] and levels_of(2, BARS) == [999, 0]
    assert levels_of(4, BARS[:4]) == [3, 2, 1, 0]


def test_without_any_noise_in_the_guess_the_picture_is_scaled_up():
    x = np.array([[1.0, -2.0]])
    for steps in (1, 3, 10):
        assert np.allclose(
            ddim_sample(lambda x, t: 0 * x, x, steps, BARS), x / np.sqrt(BARS[-1])
        )


def test_one_step_gives_the_mean_of_all_pictures():
    data = np.array([[4.0, 0.0], [0.0, 2.0], [-1.0, 1.0]])
    x = ddim_sample(
        mod.best_predictor(data, BARS),
        np.random.default_rng(1).normal(size=(50, 2)),
        1,
        BARS,
    )
    assert np.allclose(x, data.mean(axis=0), atol=0.1)


def test_few_steps_end_on_the_pictures():
    data = np.array([[4.0, 0.0], [0.0, 2.0], [-3.0, 1.0]])
    noise = np.random.default_rng(2).normal(size=(200, 2))
    x = ddim_sample(mod.best_predictor(data, BARS), noise, 20, BARS)
    distance = np.linalg.norm(x[:, None] - data, axis=2)
    assert (
        distance.min(axis=1).max() < 1e-6
        and (np.bincount(distance.argmin(axis=1)) > 20).all()
    )


def test_the_spread_of_the_data_survives():
    # For data with the variance 1 this is the perfect guess.
    x = np.random.default_rng(3).normal(size=5000)
    got = ddim_sample(lambda x, t: np.sqrt(1 - BARS[t]) * x, x, 100, BARS)
    assert abs(got.std() / x.std() - 1) < 0.02


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(4)
    x, e = rng.normal(size=(2, 5))
    before = x.copy(), e.copy()
    ddim_step(x, e, 7, 3, BARS)
    ddim_sample(lambda x, t: 0.1 * x, x, 4, BARS)
    assert np.array_equal(x, before[0]) and np.array_equal(e, before[1])
