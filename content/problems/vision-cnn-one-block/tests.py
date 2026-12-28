import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
cnn_block, block_shape = _module.cnn_block, _module.block_shape


def plain(image, kernel, pool):
    """The block written out, one number after the other."""
    filters, _, kh, kw = kernel.shape
    h, w = image.shape[1] - kh + 1, image.shape[2] - kw + 1
    maps = np.array(
        [
            [
                [(image[:, r : r + kh, c : c + kw] * k).sum() for c in range(w)]
                for r in range(h)
            ]
            for k in kernel
        ]
    )
    maps = np.where(maps > 0, maps, 0)
    return np.array(
        [
            [
                [
                    m[r : r + pool, c : c + pool].max()
                    for c in range(0, w - pool + 1, pool)
                ]
                for r in range(0, h - pool + 1, pool)
            ]
            for m in maps
        ]
    )


def test_an_edge_by_hand():
    # Dark to bright between the second and the third column.
    # The opposite filter would answer -2, and ReLU cuts it off.
    image = np.array([[[0.0, 0.0, 1.0, 1.0, 1.0]] * 5])
    edge = np.array([[-1.0, 1.0], [-1.0, 1.0]])
    got = cnn_block(image, np.array([[edge], [-edge]]))
    assert np.allclose(got, [[[2, 0], [2, 0]], [[0, 0], [0, 0]]])


def test_negative_answers_do_not_survive():
    image = -np.ones((2, 6, 6))
    assert np.array_equal(cnn_block(image, np.ones((3, 2, 3, 3))), np.zeros((3, 2, 2)))


@pytest.mark.parametrize("pool", [1, 2, 3])
def test_every_number_is_that_of_the_three_steps(pool):
    rng = np.random.default_rng(pool)
    image, kernel = rng.normal(size=(3, 9, 7)), rng.normal(size=(4, 3, 3, 2))
    got, want = cnn_block(image, kernel, pool_size=pool), plain(image, kernel, pool)
    assert got.shape == want.shape
    assert np.allclose(got, want)


def test_the_shape_by_hand():
    # 32 - 5 + 1 = 28, and half of it is 14.
    # In the second line 28 - 3 + 1 = 26 and 20 - 5 + 1 = 16, in areas of 3.
    assert tuple(block_shape((3, 32, 32), (16, 3, 5, 5))) == (16, 14, 14)
    assert tuple(block_shape((1, 28, 20), (6, 1, 3, 5), pool_size=3)) == (6, 8, 5)


def test_the_shape_is_the_one_of_the_block():
    for h, w, kh, kw, pool in [
        (5, 5, 2, 2, 2),
        (6, 9, 3, 1, 2),
        (8, 7, 1, 4, 3),
        (4, 4, 4, 3, 1),
    ]:
        image, kernel = np.ones((2, h, w)), np.ones((3, 2, kh, kw))
        assert (
            tuple(block_shape(image.shape, kernel.shape, pool))
            == cnn_block(image, kernel, pool).shape
        )


def test_the_smallest_image_that_works():
    assert tuple(block_shape((1, 4, 4), (1, 1, 3, 3))) == (1, 1, 1)


@pytest.mark.parametrize(
    "image, kernel, pool",
    [
        ((3, 8, 8), (4, 1, 3, 3), 2),
        ((1, 3, 8), (1, 1, 3, 3), 2),
        ((1, 8, 3), (1, 1, 3, 3), 2),
        ((1, 2, 2), (1, 1, 5, 5), 1),
    ],
)
def test_what_does_not_fit_is_refused(image, kernel, pool):
    with pytest.raises(ValueError):
        block_shape(image, kernel, pool)


def test_the_arrays_stay_as_they_were():
    image, kernel = -np.ones((1, 4, 4)), np.ones((1, 1, 3, 3))
    cnn_block(image, kernel)
    assert np.array_equal(image, -np.ones((1, 4, 4)))
    assert np.array_equal(kernel, np.ones((1, 1, 3, 3)))
