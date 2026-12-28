import numpy as np

from _load import load_solution

_module = load_solution(__file__)
brighten, difference = _module.brighten, _module.difference

EVERY = np.arange(256, dtype=np.uint8)


def test_pixels_that_have_room():
    got = brighten(np.array([[10, 20, 30]], np.uint8), 5)
    assert got.tolist() == [[15, 25, 35]] and got.dtype == np.uint8


def test_bright_pixels_stay_bright():
    assert brighten(np.array([200, 155, 156, 255], np.uint8), 100).tolist() == [
        255,
        255,
        255,
        255,
    ]


def test_dark_pixels_stay_dark():
    assert brighten(np.array([0, 49, 50, 51], np.uint8), -50).tolist() == [0, 0, 0, 1]


def test_every_pixel_and_every_amount():
    for amount in range(-255, 256):
        want = [min(255, max(0, pixel + amount)) for pixel in range(256)]
        got = brighten(EVERY, amount)
        assert got.tolist() == want and got.dtype == np.uint8


def test_the_difference_has_no_direction():
    a, b = np.array([10, 200, 0], np.uint8), np.array([30, 50, 255], np.uint8)
    assert difference(a, b).tolist() == [20, 150, 255] and difference(
        b, a
    ).tolist() == [20, 150, 255]


def test_every_pair_of_pixels():
    a, b = (
        np.repeat(EVERY, 256).reshape(256, 256),
        np.tile(EVERY, 256).reshape(256, 256),
    )
    got = difference(a, b)
    assert got.dtype == np.uint8 and got.tolist() == [
        [abs(i - j) for j in range(256)] for i in range(256)
    ]


def test_images_with_colors():
    rng = np.random.default_rng(0)
    a, b = rng.integers(0, 256, size=(2, 4, 5, 3), dtype=np.uint8)
    assert brighten(a, 9).shape == (4, 5, 3) and difference(a, b).shape == (4, 5, 3)
    assert np.array_equal(difference(a, b), np.maximum(a, b) - np.minimum(a, b))


def test_the_images_stay_as_they_were():
    a, b = EVERY.copy(), EVERY[::-1].copy()
    brighten(a, 77)
    difference(a, b)
    assert np.array_equal(a, EVERY) and np.array_equal(b, EVERY[::-1])
