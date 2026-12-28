import numpy as np

from _load import load_solution

mod = load_solution(__file__)
to_grayscale, channel_stats, normalize_channels = (
    mod.to_grayscale,
    mod.channel_stats,
    mod.normalize_channels,
)


def some_pictures(seed):
    rng = np.random.default_rng(seed)
    return [
        rng.integers(0, 256, size=s, dtype=np.uint8)
        for s in ((4, 5, 3), (10, 2, 3), (1, 1, 3))
    ]


def test_the_brightness_of_pure_colors():
    img = np.array([[[1.0, 0, 0], [0, 1, 0]], [[0, 0, 1], [1, 1, 1]]])
    assert np.allclose(to_grayscale(img), [[0.299, 0.587], [0.114, 1]])


def test_the_brightness_of_whole_numbers():
    got = to_grayscale(np.array([[[255, 255, 255], [10, 200, 30]]], np.uint8))
    assert got.shape == (1, 2) and np.allclose(got, [[255, 2.99 + 117.4 + 3.42]])


def test_the_numbers_of_all_pictures_together():
    images = some_pictures(0)
    pixels = np.concatenate([img.reshape(-1, 3) for img in images]).astype(float)
    mean, std = channel_stats(images)
    assert mean.shape == std.shape == (3,)
    assert np.allclose(mean, pixels.mean(axis=0)) and np.allclose(
        std, pixels.std(axis=0)
    )


def test_large_pictures_count_more():
    small, large = np.zeros((1, 1, 3)), np.full((3, 1, 3), 8.0)
    mean, std = channel_stats([small, large])
    assert np.allclose(mean, 6) and np.allclose(std, np.sqrt((36 + 3 * 4) / 4))


def test_each_color_has_numbers_of_its_own():
    img = np.stack(
        [np.arange(6.0), 10 * np.arange(6.0), 5 - np.arange(6.0)], axis=-1
    ).reshape(2, 3, 3)
    mean, std = channel_stats([img])
    assert np.allclose(mean, [2.5, 25, 2.5]) and np.allclose(std / std[0], [1, 10, 1])


def test_a_normalized_collection_has_mean_zero_and_spread_one():
    images = some_pictures(1)
    mean, std = channel_stats(images)
    new = channel_stats([normalize_channels(img, mean, std) for img in images])
    assert np.allclose(new[0], 0) and np.allclose(new[1], 1)


def test_a_dark_picture_stays_darker():
    got = normalize_channels(
        np.zeros((2, 2, 3), np.uint8),
        np.array([100.0, 50, 10]),
        np.array([50.0, 10, 20]),
    )
    assert got.shape == (2, 2, 3) and np.allclose(got, [-2, -5, -0.5])


def test_the_pictures_stay_as_they_were():
    images = some_pictures(2)
    before = [img.copy() for img in images]
    (
        channel_stats(images),
        to_grayscale(images[0]),
        normalize_channels(images[0], np.ones(3), np.ones(3)),
    )
    assert all(
        np.array_equal(a, b) and a.dtype == np.uint8 for a, b in zip(images, before)
    )
