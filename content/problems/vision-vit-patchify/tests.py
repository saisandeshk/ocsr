import time

import numpy as np
from solution import patchify, unpatchify

rng = np.random.default_rng(0)


def test_the_first_patch_is_a_square_and_no_strip():
    image = np.arange(16).reshape(1, 4, 4)
    np.testing.assert_array_equal(patchify(image, 2)[0], [0, 1, 4, 5])


def test_patches_come_in_the_order_of_reading():
    image = np.arange(24).reshape(1, 4, 6)
    np.testing.assert_array_equal(patchify(image, 2)[:, 0], [0, 2, 4, 12, 14, 16])


def test_each_patch_holds_its_channels_one_after_the_other():
    image = rng.normal(size=(3, 6, 8))
    patches = patchify(image, 2)
    assert patches.shape == (12, 12)
    # Row 1 and column 3 of the grid is patch 4 + 3
    np.testing.assert_array_equal(patches[7], image[:, 2:4, 6:8].ravel())


def test_a_single_patch_and_patches_of_one_pixel():
    image = rng.normal(size=(2, 3, 3))
    np.testing.assert_array_equal(patchify(image, 3), image.reshape(1, 18))
    np.testing.assert_array_equal(patchify(image, 1), image.reshape(2, 9).T)


def test_the_way_back_gives_the_same_image():
    for C, H, W, p in ((1, 4, 4, 2), (3, 6, 15, 3), (2, 8, 4, 4), (4, 5, 7, 1)):
        image = rng.normal(size=(C, H, W))
        np.testing.assert_array_equal(unpatchify(patchify(image, p), p, H), image)


def test_a_tall_and_a_wide_image_are_told_apart():
    patches = np.arange(24.0).reshape(6, 4)
    assert unpatchify(patches, 2, height=4).shape == (1, 4, 6)
    assert unpatchify(patches, 2, height=6).shape == (1, 6, 4)
    np.testing.assert_array_equal(
        unpatchify(patches, 2, height=6)[0, :2], [[0, 1, 4, 5], [2, 3, 6, 7]]
    )


def test_the_type_of_the_numbers_stays():
    image = np.zeros((3, 4, 4), dtype=np.uint8)
    assert patchify(image, 2).dtype == np.uint8
    assert unpatchify(patchify(image, 2), 2, 4).dtype == np.uint8


def test_a_large_picture_takes_no_time():
    image = np.zeros((3, 2048, 2048), dtype=np.float32)
    begin = time.thread_time()
    assert unpatchify(patchify(image, 8), 8, 2048).shape == image.shape
    assert time.thread_time() - begin < 2


def test_the_image_is_not_changed():
    image = rng.normal(size=(3, 4, 4))
    before = image.copy()
    patchify(image, 2)
    np.testing.assert_array_equal(image, before)
