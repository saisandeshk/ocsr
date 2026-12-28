import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
gaussian_kernel, gaussian_blur = mod.gaussian_kernel, mod.gaussian_blur


def test_the_weights_of_the_bell():
    w = gaussian_kernel(3, 2.0)
    side = np.exp(-1 / 8)
    assert np.allclose(w, np.array([side, 1, side]) / (1 + 2 * side))
    assert np.allclose(gaussian_kernel(1, 0.5), [1])


def test_the_weights_add_up_to_one_and_are_even():
    for size, sigma in ((5, 0.7), (9, 3.0), (31, 5.0)):
        w = gaussian_kernel(size, sigma)
        assert (
            w.shape == (size,)
            and np.isclose(w.sum(), 1)
            and np.allclose(w, w[::-1])
            and w.argmax() == size // 2
        )


def test_one_pixel_becomes_the_table_of_all_products():
    img, w = np.zeros((9, 11)), gaussian_kernel(5, 1.2)
    img[4, 6] = 3
    want = np.zeros((9, 11))
    want[2:7, 4:9] = 3 * np.outer(w, w)
    assert np.allclose(gaussian_blur(img, 5, 1.2), want)


def test_an_even_picture_stays_even_up_to_the_border():
    assert np.allclose(gaussian_blur(np.full((4, 6), 7), 5, 1.5), 7)


def test_it_agrees_with_one_window_for_each_pixel():
    img, w = np.random.default_rng(0).normal(size=(5, 4)), gaussian_kernel(7, 1.7)
    want = np.zeros((5, 4))
    for i, j, a, b in np.ndindex(5, 4, 7, 7):
        want[i, j] += (
            w[a] * w[b] * img[min(max(i + a - 3, 0), 4), min(max(j + b - 3, 0), 3)]
        )
    assert np.allclose(gaussian_blur(img, 7, 1.7), want)


def test_two_blurs_are_one_stronger_blur():
    img = np.random.default_rng(1).normal(size=(40, 40))
    twice = gaussian_blur(gaussian_blur(img, 25, 1.5), 25, 2.0)
    # Near the border, the repeated pixels make a small difference.
    inside = np.s_[14:-14, 14:-14]
    assert np.allclose(twice[inside], gaussian_blur(img, 25, 2.5)[inside], atol=2e-3)


def test_a_window_larger_than_the_picture():
    got = gaussian_blur(np.array([[1.0, 3.0]]), 9, 50.0)
    assert got.shape == (1, 2) and np.allclose(got, 2, atol=0.15)


def test_a_large_picture_is_fast():
    img = np.random.default_rng(2).integers(0, 256, size=(1000, 1000), dtype=np.uint8)
    before, start = img.copy(), time.thread_time()
    out = gaussian_blur(img, 31, 5.0)
    assert (
        time.thread_time() - start < 2
        and out.shape == (1000, 1000)
        and np.array_equal(img, before)
    )
    assert np.isclose(out.mean(), img.mean(), rtol=0.01)
