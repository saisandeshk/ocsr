import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
to_tiles = _module.to_tiles
from_tiles = _module.from_tiles


def test_four_tiles_of_a_small_image():
    tiles = to_tiles(np.arange(16).reshape(4, 4, 1), 2)
    assert tiles[..., 0].tolist() == [
        [[0, 1], [4, 5]],
        [[2, 3], [6, 7]],
        [[8, 9], [12, 13]],
        [[10, 11], [14, 15]],
    ]


def test_a_wide_image():
    image = np.arange(4 * 6 * 3).reshape(4, 6, 3)
    tiles = to_tiles(image, 2)
    assert tiles.shape == (6, 2, 2, 3)
    for t in range(6):
        r, c = divmod(t, 3)
        assert np.array_equal(tiles[t], image[2 * r : 2 * r + 2, 2 * c : 2 * c + 2])


def test_a_high_image():
    image = np.arange(6 * 3 * 2).reshape(6, 3, 2)
    tiles = to_tiles(image, 3)
    assert tiles.shape == (2, 3, 3, 2) and np.array_equal(tiles[1], image[3:])


def test_the_colors_of_a_pixel_stay_together():
    image = np.zeros((4, 4, 3))
    image[2, 3] = [1, 2, 3]
    assert to_tiles(image, 2)[3, 0, 1].tolist() == [1, 2, 3]


def test_the_way_back():
    rng = np.random.default_rng(0)
    for height, width, size in ((4, 6, 2), (6, 4, 2), (9, 3, 3), (8, 8, 1), (5, 5, 5)):
        image = rng.normal(size=(height, width, 3))
        assert np.array_equal(from_tiles(to_tiles(image, size), height, width), image)


def test_a_change_in_one_tile_lands_in_its_place():
    image = np.zeros((4, 6, 1))
    tiles = to_tiles(image, 2).copy()
    tiles[4] = 1
    got = from_tiles(tiles, 4, 6)[..., 0]
    assert got.sum() == 4 and (got[2:4, 2:4] == 1).all()


def test_tiles_that_do_not_fit():
    for shape in ((5, 4, 3), (4, 5, 3)):
        with pytest.raises(ValueError):
            to_tiles(np.zeros(shape), 2)


def test_the_image_is_left_as_it_was():
    image = np.arange(16).reshape(4, 4, 1)
    to_tiles(image, 2)
    assert image.shape == (4, 4, 1) and np.array_equal(image.ravel(), np.arange(16))
