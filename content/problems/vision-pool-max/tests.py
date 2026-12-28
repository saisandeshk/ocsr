import numpy as np

from _load import load_solution

max_pool2d = load_solution(__file__).max_pool2d


def test_the_largest_of_each_tile():
    image = np.array([[[1, 5, 2, 0], [3, 4, 1, 1], [0, 0, 7, 8], [0, 2, 6, 9]]])
    assert max_pool2d(image, 2).tolist() == [[[5, 2], [2, 9]]]


def test_windows_that_overlap():
    image = np.array([[[1, 5, 2], [3, 4, 1], [0, 0, 7]]])
    assert max_pool2d(image, 2, stride=1).tolist() == [[[5, 5], [4, 7]]]


def test_steps_larger_than_the_window():
    image = np.arange(25).reshape(1, 5, 5)
    assert max_pool2d(image, 2, stride=3).tolist() == [[[6, 9], [21, 24]]]


def test_each_map_is_by_itself():
    image = np.stack(
        [np.zeros((4, 4)), np.full((4, 4), 5.0), np.arange(16.0).reshape(4, 4)]
    )
    got = max_pool2d(image, 2)
    assert (
        got.shape == (3, 2, 2)
        and got[0].tolist() == [[0, 0], [0, 0]]
        and got[2].tolist() == [[5, 7], [13, 15]]
    )


def test_what_is_left_over_is_not_used():
    image = np.zeros((1, 5, 6))
    image[0, 4] = 99
    assert max_pool2d(image, 2).tolist() == [[[0, 0, 0], [0, 0, 0]]]


def test_values_below_0():
    assert max_pool2d(np.full((1, 2, 2), -3.0), 2).tolist() == [[[-3.0]]]


def test_one_window_over_everything():
    image = np.random.default_rng(0).normal(size=(4, 6, 6))
    assert np.allclose(max_pool2d(image, 6)[:, 0, 0], image.max(axis=(1, 2)))


def test_the_type_stays():
    assert max_pool2d(np.ones((1, 4, 4), dtype=np.uint8), 2).dtype == np.uint8
    assert max_pool2d(np.ones((1, 4, 4), dtype=np.float32), 2).dtype == np.float32


def test_a_small_move_inside_of_a_window_changes_nothing():
    image = np.zeros((1, 4, 4))
    image[0, 0, 0] = 1
    assert np.array_equal(
        max_pool2d(image, 2), max_pool2d(np.roll(image, (1, 1), axis=(1, 2)), 2)
    )


def test_the_image_is_left_as_it_was():
    image = np.arange(16.0).reshape(1, 4, 4)
    max_pool2d(image, 2)[:] = 0
    assert np.array_equal(image, np.arange(16.0).reshape(1, 4, 4))
