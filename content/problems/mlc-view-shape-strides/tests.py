import numpy as np
import pytest
from _load import load_solution

_module = load_solution(__file__)
windows = _module.windows
windows_2d = _module.windows_2d


def test_windows_side_by_side():
    assert windows(np.arange(5), 3).tolist() == [[0, 1, 2], [1, 2, 3], [2, 3, 4]]


def test_every_second_place():
    assert windows(np.arange(7), 3, step=2).tolist() == [
        [0, 1, 2],
        [2, 3, 4],
        [4, 5, 6],
    ]


def test_only_windows_that_fit_completely():
    assert windows(np.arange(8), 3, step=2).tolist() == [
        [0, 1, 2],
        [2, 3, 4],
        [4, 5, 6],
    ]
    assert windows(np.arange(9), 2, step=5).tolist() == [[0, 1], [5, 6]]


def test_one_window_over_everything():
    assert windows(np.arange(4), 4, step=3).tolist() == [[0, 1, 2, 3]]


def test_a_window_that_is_too_large():
    with pytest.raises(ValueError):
        windows(np.arange(3), 4)
    with pytest.raises(ValueError):
        windows_2d(np.zeros((5, 3)), 4)


def test_nothing_is_copied():
    x, image = np.arange(9.0), np.zeros((6, 7))
    w, w2 = windows(x, 3), windows_2d(image, 3)
    assert np.shares_memory(x, w) and np.shares_memory(image, w2)
    x[2] = 99
    assert w[0, 2] == w[1, 1] == w[2, 0] == 99


def test_a_view_of_a_view():
    a = np.arange(20)
    assert windows(a[1::2], 3).tolist() == windows(a[1::2].copy(), 3).tolist()
    assert windows(a[::-1], 2)[0].tolist() == [19, 18]


def test_windows_of_an_image():
    image = np.arange(20).reshape(4, 5)
    got = windows_2d(image, 2)
    assert got.shape == (3, 4, 2, 2)
    for r in range(3):
        for c in range(4):
            assert np.array_equal(got[r, c], image[r : r + 2, c : c + 2])


def test_windows_of_an_image_with_a_step():
    image = np.arange(7 * 9).reshape(7, 9)
    got = windows_2d(image, 3, step=2)
    assert got.shape == (3, 4, 3, 3) and np.array_equal(got[2, 1], image[4:7, 2:5])


def test_an_image_lying_on_its_side():
    image = np.arange(20).reshape(4, 5).T
    assert np.array_equal(windows_2d(image, 2), windows_2d(image.copy(), 2))


def test_small_numbers_have_small_strides():
    x = np.arange(6, dtype=np.uint8)
    assert windows(x, 2, step=2).tolist() == [[0, 1], [2, 3], [4, 5]]
