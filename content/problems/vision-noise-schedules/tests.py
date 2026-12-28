import math

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
alpha_bars, cosine_alpha_bars, betas_from = (
    mod.alpha_bars,
    mod.cosine_alpha_bars,
    mod.betas_from,
)


def test_three_steps_by_hand():
    assert np.allclose(alpha_bars(np.array([0.1, 0.5, 0.2])), [0.9, 0.45, 0.36])


def test_it_is_what_is_left_of_the_picture_after_many_steps():
    betas = np.array([0.05, 0.1, 0.3, 0.2, 0.4])
    rng = np.random.default_rng(0)
    start = rng.normal(size=200_000)
    x = start
    for b, bar in zip(betas, alpha_bars(betas)):
        x = np.sqrt(1 - b) * x + np.sqrt(b) * rng.normal(size=x.shape)
        assert (
            abs(np.mean(x * start) - math.sqrt(bar)) < 0.01 and abs(x.var() - 1) < 0.02
        )


def test_the_cosine_as_a_formula():
    T, s = 10, 0.05
    f = lambda u: math.cos((u / T + s) / (1 + s) * math.pi / 2) ** 2
    assert np.allclose(cosine_alpha_bars(T, s), [f(t + 1) / f(0) for t in range(T)])


def test_the_cosine_falls_all_the_way():
    bars = cosine_alpha_bars(200)
    assert (
        bars.shape == (200,)
        and (np.diff(bars) < 0).all()
        and 0.99 < bars[0] < 1
        and 0 <= bars[-1] < 1e-20
    )


def test_without_the_small_shift_the_middle_is_a_half():
    assert np.isclose(cosine_alpha_bars(100, s=0)[49], 0.5)


def test_the_shares_of_noise_come_back():
    betas = np.array([0.3, 0.01, 0.5, 0.2, 0.9])
    assert np.allclose(betas_from(np.cumprod(1 - betas)), betas)


def test_the_first_step_counts_from_the_whole_picture():
    assert np.allclose(betas_from(np.array([0.9, 0.45])), [0.1, 0.5])


def test_a_share_is_never_above_the_largest():
    bars = np.array([0.5, 0.0001, 0.00009])
    assert np.allclose(betas_from(bars), [0.5, 0.999, 0.1])
    assert np.allclose(betas_from(bars, largest=0.4), [0.4, 0.4, 0.1])


def test_the_arrays_stay_as_they_were():
    x = np.array([0.4, 0.3, 0.2])
    alpha_bars(x)
    betas_from(x)
    assert x.tolist() == [0.4, 0.3, 0.2]
