import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
flatten, pixel_of = _module.flatten, _module.pixel_of


def test_columns_run_first_then_rows_then_channels():
    image = np.array([[[1, 2, 3], [4, 5, 6]], [[7, 8, 9], [10, 11, 12]]])
    assert np.array_equal(flatten(image), np.arange(1, 13))


def test_a_batch_keeps_its_images_apart():
    images = np.arange(5 * 2 * 3 * 4).reshape(5, 2, 3, 4)
    got = flatten(images, start_dim=1)
    assert got.shape == (5, 24)
    for i in range(5):
        assert np.array_equal(got[i], flatten(images[i]))


def test_any_axis_can_be_the_first_to_go():
    x = np.arange(120).reshape(2, 3, 4, 5)
    assert flatten(x, 0).shape == (120,)
    assert flatten(x, 2).shape == (2, 3, 20)
    assert np.array_equal(flatten(x, 2)[1, 2], x[1, 2].ravel())
    assert np.array_equal(flatten(x, 3), x)


def test_an_empty_batch_keeps_its_features():
    assert flatten(np.zeros((0, 3, 4, 4)), start_dim=1).shape == (0, 48)


def test_a_position_by_hand():
    # (2 * 5 + 0) * 6 + 3 = 63
    assert tuple(pixel_of(63, (4, 5, 6))) == (2, 0, 3)
    assert tuple(pixel_of(0, (4, 5, 6))) == (0, 0, 0)
    assert tuple(pixel_of(119, (4, 5, 6))) == (3, 4, 5)


def test_every_position_leads_back_to_its_pixel():
    image = np.random.default_rng(0).normal(size=(3, 4, 5))
    flat = flatten(image)
    assert [image[tuple(pixel_of(i, image.shape))] for i in range(60)] == flat.tolist()


def test_the_array_stays_as_it_was():
    image = np.arange(8).reshape(2, 2, 2)
    flatten(image)
    assert image.shape == (2, 2, 2)


def test_the_way_back_is_your_own():
    names = {
        node.attr
        for node in ast.walk(ast.parse(Path(_module.__file__).read_text()))
        if isinstance(node, ast.Attribute)
    }
    assert not names & {"unravel_index", "ndindex", "argwhere"}
