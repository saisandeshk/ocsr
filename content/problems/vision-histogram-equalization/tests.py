import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
equalize_histogram = mod.equalize_histogram


def test_two_values_go_to_the_ends_of_the_scale():
    got = equalize_histogram(np.array([[100, 101], [101, 100]], np.uint8))
    assert np.array_equal(got, [[0, 255], [255, 0]])


def test_three_values_counted_by_hand():
    img = np.array([[10, 10, 10, 20], [20, 200, 200, 200]], np.uint8)
    # c is 3, 5 and 8. So the middle value becomes 255 * 2 / 5.
    assert np.array_equal(
        equalize_histogram(img), [[0, 0, 0, 102], [102, 255, 255, 255]]
    )


def test_it_agrees_with_counting_for_each_pixel():
    img = np.random.default_rng(0).integers(40, 90, size=(9, 13), dtype=np.uint8)
    darkest = (img == img.min()).sum()
    want = [
        [
            np.round(255 * ((img <= v).sum() - darkest) / (img.size - darkest))
            for v in row
        ]
        for row in img
    ]
    assert np.array_equal(equalize_histogram(img), want)


def test_a_picture_with_one_value_stays_as_it_is():
    for value in (0, 7, 255):
        img = np.full((3, 5), value, np.uint8)
        assert np.array_equal(equalize_histogram(img), img)


def test_the_order_of_the_pixels_is_kept():
    img = np.random.default_rng(1).binomial(255, 0.3, size=(30, 30)).astype(np.uint8)
    new = equalize_histogram(img).ravel()[np.argsort(img, axis=None)].astype(int)
    assert np.all(np.diff(new) >= 0) and new[0] == 0 and new[-1] == 255


def test_a_dark_picture_fills_the_scale_evenly():
    img = np.random.default_rng(2).binomial(200, 0.2, size=(100, 100)).astype(np.uint8)
    new = np.sort(equalize_histogram(img), axis=None)
    assert np.abs(new - np.linspace(0, 255, 10_000)).max() < 20


def test_type_and_shape_and_a_large_picture():
    img = np.random.default_rng(3).integers(0, 256, size=(2000, 1999), dtype=np.uint8)
    before, start = img.copy(), time.thread_time()
    got = equalize_histogram(img)
    assert time.thread_time() - start < 1.5
    assert (
        got.dtype == np.uint8 and got.shape == img.shape and np.array_equal(img, before)
    )
