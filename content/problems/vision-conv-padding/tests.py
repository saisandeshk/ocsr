import numpy as np
import pytest
from _load import load_solution

conv2d_with_padding = load_solution(__file__).conv2d_with_padding


def test_without_a_frame_the_image_shrinks():
    image = np.arange(20.0).reshape(4, 5)
    got = conv2d_with_padding(image, np.ones((3, 3)))
    assert got.shape == (2, 3) and got[0, 0] == image[:3, :3].sum()


def test_with_a_frame_it_keeps_its_size():
    for kernel in ((1, 1), (3, 3), (5, 5), (3, 1), (1, 5), (7, 3)):
        assert conv2d_with_padding(np.ones((6, 8)), np.ones(kernel), "same").shape == (
            6,
            8,
        ), kernel


def test_the_frame_is_made_of_zeros():
    got = conv2d_with_padding(np.ones((3, 4)), np.ones((3, 3)), "same")
    assert got.tolist() == [[4, 6, 6, 4], [6, 9, 9, 6], [4, 6, 6, 4]]


def test_a_filter_that_is_not_square():
    # Only the row counts: three neighbors side by side.
    got = conv2d_with_padding(
        np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]), np.ones((1, 3)), "same"
    )
    assert got.tolist() == [[3, 6, 5], [9, 15, 11]]
    got = conv2d_with_padding(
        np.array([[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]), np.ones((3, 1)), "same"
    )
    assert got.tolist() == [[4, 6], [9, 12], [8, 10]]


def test_a_filter_with_a_1_in_the_middle_changes_nothing():
    kernel = np.zeros((5, 5))
    kernel[2, 2] = 1
    image = np.random.default_rng(0).normal(size=(6, 7))
    assert np.allclose(conv2d_with_padding(image, kernel, "same"), image)


def test_the_inside_is_the_same_as_without_a_frame():
    rng = np.random.default_rng(1)
    image, kernel = rng.normal(size=(7, 8)), rng.normal(size=(5, 3))
    same, valid = (conv2d_with_padding(image, kernel, p) for p in ("same", "valid"))
    assert np.allclose(same[2:-2, 1:-1], valid)


def test_a_filter_larger_than_the_image():
    assert conv2d_with_padding(np.ones((2, 2)), np.ones((5, 5)), "same").tolist() == [
        [4, 4],
        [4, 4],
    ]


def test_an_even_filter_has_no_middle():
    for kernel in ((2, 2), (3, 4), (2, 3)):
        with pytest.raises(ValueError):
            conv2d_with_padding(np.ones((5, 5)), np.ones(kernel), "same")
    assert conv2d_with_padding(np.ones((5, 5)), np.ones((2, 2)), "valid").shape == (
        4,
        4,
    )


def test_an_unknown_word_is_an_error():
    with pytest.raises(ValueError):
        conv2d_with_padding(np.ones((3, 3)), np.ones((3, 3)), "full")


def test_the_image_is_left_as_it_was():
    image = np.ones((3, 3))
    conv2d_with_padding(image, np.ones((3, 3)), "same")
    assert image.shape == (3, 3) and (image == 1).all()
