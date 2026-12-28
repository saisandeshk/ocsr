import numpy as np

from _load import load_solution

mod = load_solution(__file__)
PatchCoder = mod.PatchCoder


def noisy(shape, seed=0):
    return np.random.default_rng(seed).normal(size=shape)


def test_the_short_form_has_the_right_shape():
    coder = PatchCoder(noisy((5, 8, 12, 3)), f=4, c=6)
    assert coder.encode(noisy((2, 8, 12, 3), 1)).shape == (2, 2, 3, 6)
    assert coder.decode(np.zeros((2, 2, 3, 6))).shape == (2, 8, 12, 3)


def test_pictures_of_another_size_fit_as_well():
    coder = PatchCoder(noisy((5, 8, 8, 1)), f=4, c=3)
    latents = coder.encode(noisy((1, 16, 4, 1)))
    assert latents.shape == (1, 4, 1, 3) and coder.decode(latents).shape == (
        1,
        16,
        4,
        1,
    )


def test_with_all_directions_nothing_is_lost():
    x = noisy((6, 6, 4, 2)) * 3 + 7
    coder = PatchCoder(x, f=2, c=8)
    new = noisy((2, 6, 4, 2), 1)
    assert np.allclose(coder.decode(coder.encode(new)), new)


def test_the_training_pictures_get_the_spread_one():
    x = noisy((20, 8, 8, 3)) * np.array([10.0, 1.0, 0.1]) + 50
    latents = PatchCoder(x, f=2, c=5).encode(x)
    assert np.isclose(latents.var(), 1) and np.allclose(latents.mean(axis=(0, 1, 2)), 0)


def test_one_scale_serves_all_directions():
    x = noisy((30, 8, 8, 3)) * np.array([10.0, 1.0, 0.1])
    spread = PatchCoder(x, f=2, c=6).encode(x).std(axis=(0, 1, 2))
    # Four pixels of the strong color, then the weak one, about ten times smaller.
    assert (spread[:4] > 5 * spread[4]).all() and np.all(np.diff(spread) < 1e-9)


def test_patches_made_of_two_patterns_need_two_numbers():
    rng = np.random.default_rng(3)
    patterns = rng.normal(size=(2, 4, 4, 3))
    amounts = rng.normal(size=(10, 2, 2))
    x = (
        np.concatenate(
            [
                np.einsum("nk,kijc->nijc", amounts[:, side], patterns)
                for side in range(2)
            ],
            axis=2,
        )
        + 5
    )
    coder = PatchCoder(x, f=4, c=2)
    assert x.shape == (10, 4, 8, 3) and np.allclose(coder.decode(coder.encode(x)), x)


def test_no_other_two_directions_lose_less():
    x = noisy((40, 4, 4, 1)) + np.linspace(-1, 1, 40)[:, None, None, None]
    coder = PatchCoder(x, f=2, c=2)
    lost = ((coder.decode(coder.encode(x)) - x) ** 2).sum()
    table = mod.cut(x, 2).reshape(-1, 4)
    table = table - table.mean(axis=0)
    # What is lost is the sum of the two smallest eigenvalues of the scatter matrix.
    assert np.isclose(lost, np.linalg.eigvalsh(table.T @ table)[:2].sum())


def test_an_empty_short_form_is_the_mean_patch():
    x = noisy((9, 4, 4, 2)) + 3
    got = PatchCoder(x, f=2, c=3).decode(np.zeros((1, 1, 1, 3)))
    assert np.allclose(
        got, mod.join(mod.cut(x, 2).mean(axis=(0, 1, 2)).reshape(1, 1, 1, 8), 2)
    )


def test_the_pictures_stay_as_they_were():
    x = noisy((4, 4, 4, 3))
    before = x.copy()
    coder = PatchCoder(x, f=2, c=2)
    latents = coder.encode(x)
    kept = latents.copy()
    coder.decode(latents)
    assert np.array_equal(x, before) and np.array_equal(latents, kept)
