import numpy as np

from _load import load_solution

mod = load_solution(__file__)
step_by_step, q_sample = mod.step_by_step, mod.q_sample

BETAS = np.linspace(0.01, 0.3, 12)
BARS = np.cumprod(1 - BETAS)


def test_one_step_by_hand():
    # The root of 0.64 is 0.8, and that of 0.36 is 0.6.
    got = step_by_step(np.array([1.0, -2.0]), np.array([0.36]), np.array([[10.0, 0.0]]))
    assert np.allclose(got, [6.8, -1.6])


def test_every_step_has_its_own_noise():
    x, noises = np.array([2.0]), np.array([[1.0], [-1.0]])
    first = np.sqrt(0.9) * 2 + np.sqrt(0.1)
    assert np.allclose(
        step_by_step(x, np.array([0.1, 0.5]), noises),
        np.sqrt(0.5) * first - np.sqrt(0.5),
    )


def test_no_step_changes_nothing():
    x = np.arange(6.0).reshape(2, 3)
    assert np.array_equal(step_by_step(x, np.zeros(0), np.zeros((0, 2, 3))), x)


def test_a_jump_by_hand():
    x, noise = np.array([[1.0, 2.0], [1.0, 2.0]]), np.array([[1.0, -1.0], [1.0, -1.0]])
    got = q_sample(x, np.array([1, 0]), np.array([0.64, 0.36]), noise)
    assert np.allclose(got, [[0.6 + 0.8, 1.2 - 0.8], [0.8 + 0.6, 1.6 - 0.6]])


def test_each_picture_has_a_step_of_its_own():
    # 3 pictures of 3 x 3 pixels: factors that lie along the columns would fit as well.
    rng = np.random.default_rng(0)
    x, noise, t = (
        rng.normal(size=(3, 3, 3)),
        rng.normal(size=(3, 3, 3)),
        np.array([11, 0, 5]),
    )
    got = q_sample(x, t, BARS, noise)
    for i in range(3):
        assert np.allclose(
            got[i], np.sqrt(BARS[t[i]]) * x[i] + np.sqrt(1 - BARS[t[i]]) * noise[i]
        )


def test_any_number_of_axes_goes():
    rng = np.random.default_rng(1)
    t = np.array([2, 7])
    for shape in ((2,), (2, 5), (2, 3, 4, 5)):
        x, noise = rng.normal(size=shape), rng.normal(size=shape)
        got = q_sample(x, t, BARS, noise)
        assert got.shape == shape and np.allclose(
            got[1], np.sqrt(BARS[7]) * x[1] + np.sqrt(1 - BARS[7]) * noise[1]
        )


def test_the_steps_and_the_jump_agree_without_noise():
    x = np.random.default_rng(2).normal(size=(1, 4, 4))
    slow = step_by_step(x[0], BETAS, np.zeros((12, 4, 4)))
    assert np.allclose(q_sample(x, np.array([11]), BARS, np.zeros_like(x))[0], slow)


def test_the_noise_of_all_steps_adds_up_to_one_portion():
    rng = np.random.default_rng(3)
    noises = rng.normal(size=(12, 100_000))
    noise_part = step_by_step(np.zeros(100_000), BETAS, noises)
    jump = q_sample(
        np.zeros((1, 100_000)), np.array([11]), BARS, rng.normal(size=(1, 100_000))
    )
    assert (
        abs(noise_part.std() - np.sqrt(1 - BARS[11])) < 0.01
        and abs(jump.std() - noise_part.std()) < 0.01
    )


def test_pictures_and_noise_stay_as_they_were():
    rng = np.random.default_rng(4)
    x, noise = rng.normal(size=(2, 3)), rng.normal(size=(2, 3))
    before = x.copy(), noise.copy()
    q_sample(x, np.array([1, 2]), BARS, noise)
    step_by_step(x, BETAS[:1], noise[None])
    assert np.array_equal(x, before[0]) and np.array_equal(noise, before[1])
