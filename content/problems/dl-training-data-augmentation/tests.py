from collections import Counter

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
horizontal_flip, random_crop, augment = (
    _module.horizontal_flip,
    _module.random_crop,
    _module.augment,
)


def test_left_and_right_are_exchanged():
    image = np.array([[1, 2, 3], [4, 5, 6]])
    assert np.array_equal(horizontal_flip(image), [[3, 2, 1], [6, 5, 4]])


def test_the_colors_of_a_pixel_stay_in_order():
    image = np.arange(12).reshape(2, 2, 3)
    assert np.array_equal(
        horizontal_flip(image), [[[3, 4, 5], [0, 1, 2]], [[9, 10, 11], [6, 7, 8]]]
    )


def test_a_crop_is_a_window_of_the_image():
    # The number at row r and column c is 10 r + c,
    # so the corner says where the window began.
    image = np.arange(50).reshape(5, 10)
    crop = random_crop(image, 2, 4, np.random.default_rng(0))
    top, left = divmod(crop[0, 0], 10)
    assert crop.shape == (2, 4)
    assert np.array_equal(crop, image[top : top + 2, left : left + 4])


def test_every_place_is_equally_likely():
    # A window of 2 x 3 fits into 4 x 5 at 3 x 3 places.
    # Of 9000 draws each gets 1000, give or take 150.
    image, rng = np.arange(20).reshape(4, 5), np.random.default_rng(1)
    corners = Counter(int(random_crop(image, 2, 3, rng)[0, 0]) for _ in range(9000))
    assert sorted(corners) == [0, 1, 2, 5, 6, 7, 10, 11, 12]
    assert all(850 < count < 1150 for count in corners.values())


def test_a_window_as_large_as_the_image():
    image = np.arange(24).reshape(2, 4, 3)
    assert np.array_equal(random_crop(image, 2, 4, np.random.default_rng(2)), image)


def test_without_padding_only_the_mirror_remains():
    images = np.arange(1, 2 * 3 * 2 * 100 + 1).reshape(100, 2, 3, 2)
    got = augment(images, 0, np.random.default_rng(3))
    assert got.shape == images.shape
    mirrored = [np.array_equal(g, i[:, ::-1]) for g, i in zip(got, images)]
    same = [np.array_equal(g, i) for g, i in zip(got, images)]
    assert all(a or b for a, b in zip(mirrored, same))
    assert 30 < sum(mirrored) < 70


def test_every_image_gets_its_own_shift_and_mirror():
    # One padded row and column on each side: nine places, each as it is or mirrored.
    image = np.arange(1, 13).reshape(3, 4, 1)
    padded = np.pad(image[..., 0], 1)
    windows = [padded[r : r + 3, c : c + 4] for r in range(3) for c in range(3)]
    want = {w.tobytes() for w in windows} | {w[:, ::-1].tobytes() for w in windows}
    got = augment(np.stack([image] * 400), 1, np.random.default_rng(4))
    assert {version[..., 0].tobytes() for version in got} == want


def test_the_same_seed_gives_the_same_images():
    images = np.random.default_rng(5).normal(size=(6, 4, 4, 3))
    first, second = (augment(images, 2, np.random.default_rng(9)) for _ in range(2))
    assert np.array_equal(first, second)


def test_whole_numbers_stay_whole_numbers():
    images = np.ones((2, 3, 3, 1), dtype=np.uint8)
    assert augment(images, 1, np.random.default_rng(6)).dtype == np.uint8


def test_the_images_stay_as_they_were():
    images = np.arange(24).reshape(2, 3, 4, 1)
    before = images.copy()
    augment(images, 1, np.random.default_rng(7))
    assert np.array_equal(images, before)
