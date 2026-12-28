import numpy as np
import pytest

from _load import load_solution

mod = load_solution(__file__)
to_batch, to_images = mod.to_batch, mod.to_images

ZERO, ONE = np.zeros(3), np.ones(3)
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])


def pictures(n, height, width, seed=0):
    return list(
        np.random.default_rng(seed).integers(
            256, size=(n, height, width, 3), dtype=np.uint8
        )
    )


def test_the_shape_and_the_type_of_a_batch():
    batch = to_batch(pictures(4, 5, 7), MEAN, STD)
    assert batch.shape == (4, 3, 5, 7) and batch.dtype == np.float32


def test_each_color_becomes_a_plane():
    picture = np.zeros((2, 4, 3), dtype=np.uint8)
    picture[:, 0, 1] = 255  # green on the left edge
    batch = to_batch([picture], ZERO, ONE)
    assert (
        batch[0, 1].tolist() == [[1, 0, 0, 0], [1, 0, 0, 0]]
        and not batch[0, 0].any()
        and not batch[0, 2].any()
    )


def test_every_element_is_at_its_place():
    images = pictures(2, 3, 4)
    batch = to_batch(images, MEAN, STD)
    for n, c, h, w in np.ndindex(2, 3, 3, 4):
        assert np.isclose(
            batch[n, c, h, w], (images[n][h, w, c] / 255 - MEAN[c]) / STD[c], atol=1e-6
        )


def test_the_colors_are_scaled_even_if_the_width_is_three():
    batch = to_batch(
        [np.full((3, 3, 3), 255, dtype=np.uint8)],
        np.array([0.0, 0.5, 1.0]),
        np.array([1.0, 0.5, 2.0]),
    )
    assert (
        np.allclose(batch[0, 0], 1)
        and np.allclose(batch[0, 1], 1)
        and np.allclose(batch[0, 2], 0)
    )


def test_a_single_picture_keeps_the_axis_of_the_batch():
    assert to_batch(pictures(1, 1, 1), ZERO, ONE).shape == (1, 3, 1, 1)
    assert to_images(np.zeros((1, 3, 1, 1), dtype=np.float32), ZERO, ONE).shape == (
        1,
        1,
        1,
        3,
    )


def test_there_and_back_gives_every_byte_again():
    all_bytes = np.arange(768).reshape(16, 16, 3).astype(np.uint8)
    images = [all_bytes, all_bytes[::-1]]
    got = to_images(to_batch(images, MEAN, STD), MEAN, STD)
    assert got.dtype == np.uint8 and np.array_equal(got, np.stack(images))


def test_numbers_beyond_the_ends_do_not_start_over():
    batch = np.array([-0.3, 1.2, 0.5], dtype=np.float32).reshape(1, 3, 1, 1)
    assert to_images(batch, ZERO, ONE).tolist() == [[[[0, 255, 128]]]]


def test_pictures_of_different_sizes_are_an_error():
    with pytest.raises(ValueError):
        to_batch(pictures(1, 4, 5) + pictures(1, 5, 4), ZERO, ONE)


def test_the_pictures_and_the_batch_stay():
    images = pictures(2, 3, 5)
    before = [i.copy() for i in images]
    batch = to_batch(images, MEAN, STD)
    copy = batch.copy()
    to_images(batch, MEAN, STD)
    assert all(np.array_equal(a, b) for a, b in zip(images, before)) and np.array_equal(
        batch, copy
    )
