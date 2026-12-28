import time

import numpy as np

from _load import load_solution

conv2d_im2col = load_solution(__file__).conv2d_im2col


def slow(image, kernel):
    out, _, kH, kW = kernel.shape
    _, H, W = image.shape
    got = np.zeros((out, H - kH + 1, W - kW + 1))
    for f, i, j in np.ndindex(got.shape):
        got[f, i, j] = np.sum(image[:, i : i + kH, j : j + kW] * kernel[f])
    return got


def test_one_place_by_hand():
    image, kernel = (
        np.array([[[1.0, 2.0], [3.0, 4.0]]]),
        np.array([[[[1.0, 10.0], [100.0, 1000.0]]]]),
    )
    assert conv2d_im2col(image, kernel).tolist() == [[[4321.0]]]


def test_a_row_of_places():
    image, kernel = (
        np.array([[[1.0, 2.0, 3.0]]]),
        np.array([[[[1.0, 1.0]]], [[[1.0, -1.0]]]]),
    )
    assert conv2d_im2col(image, kernel).tolist() == [[[3, 5]], [[-1, -1]]]


def test_all_lengths_are_different():
    rng = np.random.default_rng(0)
    image, kernel = rng.normal(size=(4, 7, 9)), rng.normal(size=(5, 4, 2, 3))
    got = conv2d_im2col(image, kernel)
    assert got.shape == (5, 6, 7) and np.allclose(got, slow(image, kernel))


def test_all_lengths_are_equal():
    # Every mix-up of two axes has a shape that fits here.
    rng = np.random.default_rng(1)
    image, kernel = rng.normal(size=(3, 5, 5)), rng.normal(size=(3, 3, 3, 3))
    assert np.allclose(conv2d_im2col(image, kernel), slow(image, kernel))


def test_a_filter_as_large_as_the_image():
    rng = np.random.default_rng(2)
    image, kernel = rng.normal(size=(2, 4, 3)), rng.normal(size=(6, 2, 4, 3))
    assert np.allclose(conv2d_im2col(image, kernel), slow(image, kernel))


def test_a_filter_of_one_pixel_mixes_the_layers():
    rng = np.random.default_rng(3)
    image, kernel = rng.normal(size=(3, 4, 4)), rng.normal(size=(2, 3, 1, 1))
    assert np.allclose(
        conv2d_im2col(image, kernel),
        np.einsum("fc,chw->fhw", kernel[:, :, 0, 0], image),
    )


def test_a_layer_of_a_real_size():
    rng = np.random.default_rng(4)
    image, kernel = rng.normal(size=(3, 224, 224)), rng.normal(size=(64, 3, 3, 3))
    start = time.thread_time()
    got = conv2d_im2col(image, kernel)
    took = time.thread_time() - start
    assert (
        np.isclose(got[63, 221, 221], np.sum(image[:, 221:, 221:] * kernel[63]))
        and took < 2
    ), f"{took:.1f} seconds"


def test_nothing_that_was_passed_in_is_changed():
    image, kernel = np.ones((1, 3, 3)), np.ones((1, 1, 2, 2))
    conv2d_im2col(image, kernel)[:] = 0
    assert (image == 1).all() and (kernel == 1).all()
