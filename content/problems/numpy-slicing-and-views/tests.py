import numpy as np

from _load import load_solution

_module = load_solution(__file__)
add_frame = _module.add_frame
inside = _module.inside


def test_a_frame_of_one_pixel():
    image = np.ones((4, 5), dtype=int)
    assert add_frame(image, 1, 0) is None
    assert image.tolist() == [
        [0, 0, 0, 0, 0],
        [0, 1, 1, 1, 0],
        [0, 1, 1, 1, 0],
        [0, 0, 0, 0, 0],
    ]


def test_a_wider_frame_on_a_wide_image():
    image = np.ones((5, 8))
    add_frame(image, 2, 7)
    want = np.full((5, 8), 7.0)
    want[2:3, 2:6] = 1
    assert np.array_equal(image, want)


def test_a_width_of_0_paints_nothing():
    image = np.ones((3, 4))
    add_frame(image, 0, 9)
    assert (image == 1).all() and inside(image, 0).shape == (3, 4)


def test_what_is_inside():
    image = np.arange(30).reshape(5, 6)
    assert np.array_equal(inside(image, 1), image[1:4, 1:5]) and np.array_equal(
        inside(image, 2), image[2:3, 2:4]
    )


def test_writing_into_the_inside_changes_the_image():
    image = np.zeros((4, 4))
    inside(image, 1)[:] = 5
    assert (
        np.shares_memory(image, inside(image, 1))
        and image.sum() == 20
        and image[1, 1] == 5
        and image[0].sum() == 0
    )


def test_a_frame_that_leaves_nothing_inside():
    for width in (2, 3, 4, 50):
        image = np.ones((4, 5))
        add_frame(image, width, 0)
        # With a width of 2, one pixel is left in the row, but no row.
        assert (image == 0).all() and inside(image, width).size == 0


def test_a_color_image():
    image = np.zeros((4, 4, 3))
    add_frame(image, 1, np.array([1.0, 2.0, 3.0]))
    assert (
        image[0, 2].tolist()
        == image[3, 3].tolist()
        == image[2, 0].tolist()
        == [1, 2, 3]
    )
    assert (image[1:3, 1:3] == 0).all() and inside(image, 1).shape == (2, 2, 3)


def test_the_frame_and_the_inside_are_the_whole_image():
    for width in range(4):
        image = np.zeros((7, 8), dtype=int)
        add_frame(image, width, 1)
        inside(image, width)[:] += 1
        assert (image == 1).all()
