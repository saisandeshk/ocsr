import numpy as np

from _load import load_solution

mod = load_solution(__file__)
ddpm_step, sample = mod.ddpm_step, mod.sample

BETAS = np.linspace(0.0001, 0.02, 1000)
BARS = np.cumprod(1 - BETAS)


def test_a_step_by_hand():
    # beta 0.36, so its roots are 0.8 and 0.6. The bar at step 1 is 0.75 * 0.64 = 0.48.
    betas = np.array([0.25, 0.36])
    got = ddpm_step(
        np.array([1.0]),
        np.array([0.5]),
        1,
        betas,
        np.cumprod(1 - betas),
        np.array([2.0]),
    )
    assert np.allclose(got, (1 - 0.36 / np.sqrt(0.52) * 0.5) / 0.8 + 0.6 * 2)


def test_the_last_step_adds_nothing():
    betas = np.array([0.19, 0.5])
    x, e = np.array([[1.0, -1.0]]), np.array([[0.2, 0.0]])
    want = (x - 0.19 / np.sqrt(0.19) * e) / 0.9
    bars = np.cumprod(1 - betas)
    assert np.allclose(ddpm_step(x, e, 0, betas, bars, None), want)
    assert np.allclose(ddpm_step(x, e, 0, betas, bars, np.full((1, 2), 9.0)), want)


def test_with_the_true_noise_the_last_step_finds_the_picture():
    rng = np.random.default_rng(0)
    x, e = rng.normal(size=(3, 4, 4)), rng.normal(size=(3, 4, 4))
    noisy = np.sqrt(BARS[0]) * x + np.sqrt(1 - BARS[0]) * e
    assert np.allclose(ddpm_step(noisy, e, 0, BETAS, BARS, None), x)


def test_the_steps_go_from_the_last_to_the_first():
    seen = []
    sample(
        lambda x, t: seen.append(t) or np.zeros_like(x),
        BETAS[:5],
        (2, 3),
        np.random.default_rng(0),
    )
    assert seen == [4, 3, 2, 1, 0]


def test_the_generator_is_used_in_the_agreed_order():
    betas = np.array([0.1, 0.2, 0.3])
    rng = np.random.default_rng(5)
    start, z2, z1 = np.random.default_rng(5).normal(size=(3, 2, 4))
    x = (start / np.sqrt(0.7) + np.sqrt(0.3) * z2) / np.sqrt(0.8) + np.sqrt(0.2) * z1
    assert np.allclose(sample(lambda x, t: 0 * x, betas, (2, 4), rng), x / np.sqrt(0.9))
    # Nothing was drawn for the last step.
    follow = np.random.default_rng(5)
    follow.normal(size=(3, 2, 4))
    assert rng.normal() == follow.normal()


def test_the_variance_of_the_data_comes_out():
    # For data with the variance 1, the perfect guess is this one.
    # Without fresh noise, all would shrink to 0.006.
    x = sample(
        lambda x, t: np.sqrt(1 - BARS[t]) * x,
        BETAS,
        (20_000,),
        np.random.default_rng(1),
    )
    assert abs(x.std() - 1) < 0.02 and abs(x.mean()) < 0.03


def test_every_walk_ends_on_a_point_as_often_as_it_occurs():
    data = np.array([[3.0], [3.0], [3.0], [-1.0]])
    x = sample(
        mod.best_predictor(data, BARS), BETAS, (2000, 1), np.random.default_rng(2)
    )
    distance = np.abs(x - np.array([[3.0, -1.0]]))
    assert distance.min(axis=1).max() < 1e-6
    assert abs(np.mean(distance[:, 0] < 1e-6) - 0.75) < 0.05


def test_the_arrays_stay_as_they_were():
    rng = np.random.default_rng(3)
    x, e, z = rng.normal(size=(3, 5))
    before = x.copy(), e.copy(), z.copy()
    ddpm_step(x, e, 7, BETAS, BARS, z)
    assert (
        np.array_equal(x, before[0])
        and np.array_equal(e, before[1])
        and np.array_equal(z, before[2])
    )
