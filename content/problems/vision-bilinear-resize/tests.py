import numpy as np

from _load import load_solution

mod = load_solution(__file__)
sample, bilinear_resize = mod.sample, mod.bilinear_resize


def test_whole_places_are_the_pixels_themselves():
    img = np.random.default_rng(0).normal(size=(4, 6))
    y, x = np.indices(img.shape).astype(float)
    assert np.allclose(sample(img, y, x), img)


def test_the_four_pixels_around_a_place():
    img = np.array([[1.0, 2.0], [10.0, 30.0]])
    got = sample(img, np.array([0.25, 0.0]), np.array([0.5, 0.75]))
    assert np.allclose(got, [0.75 * 1.5 + 0.25 * 20, 1.75])


def test_places_outside_take_the_nearest_value():
    img = np.arange(6).reshape(2, 3)
    got = sample(
        img, np.array([[-5.0, 0.5], [7.0, 1.0]]), np.array([[-0.1, 99.0], [1.5, 2.0]])
    )
    assert np.allclose(got, [[0, 3.5], [4.5, 5]])


def test_a_plane_stays_a_plane():
    # For a + b y + c x, the mixture of four pixels is exact.
    rng, (r, c) = np.random.default_rng(1), np.indices((5, 7))
    y, x = rng.uniform(0, 4, size=50), rng.uniform(0, 6, size=50)
    assert np.allclose(sample(3 + 2 * r - 0.5 * c, y, x), 3 + 2 * y - 0.5 * x)


def test_a_row_of_two_pixels_becomes_four():
    assert np.allclose(
        bilinear_resize(np.array([[0.0, 1.0]]), 1, 4), [[0, 0.25, 0.75, 1]]
    )
    assert np.allclose(
        bilinear_resize(np.array([[0.0], [4.0]]), 4, 1)[:, 0], [0, 1, 3, 4]
    )


def test_the_same_size_and_even_pictures_do_not_change():
    img = np.random.default_rng(2).normal(size=(3, 5))
    assert np.allclose(bilinear_resize(img, 3, 5), img)
    assert np.allclose(bilinear_resize(np.full((3, 5), 2.5), 8, 2), 2.5)


def test_a_mirrored_picture_gives_the_mirrored_result():
    img = np.random.default_rng(3).normal(size=(4, 5))
    for size in ((7, 9), (3, 2), (8, 10)):
        assert np.allclose(
            bilinear_resize(img[::-1, ::-1], *size),
            bilinear_resize(img, *size)[::-1, ::-1],
        )


def test_half_the_size_takes_the_mean_of_four():
    img = np.random.default_rng(4).normal(size=(6, 8))
    want = img.reshape(3, 2, 4, 2).mean(axis=(1, 3))
    got = bilinear_resize(img, 3, 4)
    assert got.shape == (3, 4) and np.allclose(got, want)
