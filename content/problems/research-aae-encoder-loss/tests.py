import numpy as np

from _load import load_solution

mod = load_solution(__file__)
judge_gradient, fooling_gradient = mod.judge_gradient, mod.fooling_gradient


def judge(w, z):
    return 1 / (1 + np.exp(-(w[0] + w[1] * z + w[2] * z * z)))


def judge_loss(w, dice, codes):
    return -np.mean(np.log(judge(w, dice))) - np.mean(np.log(1 - judge(w, codes)))


def slope(f, x, h=1e-6):
    out = np.zeros_like(x)
    for i in range(len(x)):
        step = np.zeros_like(x)
        step[i] = h
        out[i] = (f(x + step) - f(x - step)) / (2 * h)
    return out


def test_a_judge_without_an_opinion():
    # D = 1/2 everywhere. Rolls 1 and 3, one code 4.
    got = judge_gradient(np.zeros(3), np.array([1.0, 3.0]), np.array([4.0]))
    assert np.allclose(got, [-0.5 + 0.5, -0.5 * 2 + 0.5 * 4, -0.5 * 5 + 0.5 * 16])
    assert np.allclose(fooling_gradient(np.zeros(3), np.array([1.0, -2.0])), 0)


def test_the_judge_learns_from_its_own_loss():
    rng = np.random.default_rng(0)
    dice, codes = rng.normal(size=7), rng.normal(2, 1, size=4)
    for _ in range(4):
        w = rng.normal(size=3)
        assert np.allclose(
            judge_gradient(w, dice, codes),
            slope(lambda v: judge_loss(v, dice, codes), w),
            atol=1e-7,
        )


def test_the_encoder_learns_to_be_believed():
    rng = np.random.default_rng(1)
    codes = rng.normal(size=5)
    for _ in range(4):
        w = rng.normal(size=3)
        want = slope(lambda z: -np.mean(np.log(judge(w, z))), codes)
        assert np.allclose(fooling_gradient(w, codes), want, atol=1e-7)


def test_a_sure_judge_still_teaches_the_encoder():
    # The score is -30 + 3 z: at z = 0, D is almost 0,
    # and the slope is nearly the full -3.
    got = fooling_gradient(np.array([-30.0, 3.0, 0.0]), np.array([0.0]))
    assert np.allclose(got, [-3.0])


def test_the_two_pull_in_opposite_directions():
    w, codes = np.array([0.5, -1.0, 0.2]), np.array([2.0, 1.5])
    loss = lambda w, z: np.mean(np.log(judge(w, z)))
    learned = w - 0.01 * judge_gradient(w, np.array([0.0]), codes)
    assert (
        loss(learned, codes)
        < loss(w, codes)
        < loss(w, codes - 0.01 * fooling_gradient(w, codes))
    )


def test_when_mean_and_spread_agree_the_judge_has_nothing_to_learn():
    dice, codes = (
        np.array([-1.0, 1.0, -1.0, 1.0]),
        np.array([np.sqrt(2), -np.sqrt(2), 0.0, 0.0]),
    )
    assert np.allclose(judge_gradient(np.zeros(3), dice, codes), 0)


def test_after_the_training_the_codes_look_like_dice():
    encode, decode = mod.train(1500)
    x = np.random.default_rng(2).normal(10, 2, size=4000)
    z = encode(x)
    assert (
        abs(z.mean()) < 0.35
        and abs(z.std() - 1) < 0.15
        and np.mean((decode(z) - x) ** 2) < 0.3
    )


def test_the_arrays_stay_as_they_were():
    w, dice, codes = np.array([0.1, 0.2, 0.3]), np.array([1.0, 2.0]), np.array([3.0])
    judge_gradient(w, dice, codes)
    fooling_gradient(w, codes)
    assert (
        w.tolist() == [0.1, 0.2, 0.3]
        and dice.tolist() == [1.0, 2.0]
        and codes.tolist() == [3.0]
    )
