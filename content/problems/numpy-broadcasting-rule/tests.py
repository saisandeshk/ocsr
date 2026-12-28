import itertools

import numpy as np
import pytest
from _load import load_solution

stretch = load_solution(__file__).stretch


def test_a_row_becomes_many():
    assert stretch(np.array([1, 2, 3]), (2, 3)).tolist() == [[1, 2, 3], [1, 2, 3]]


def test_a_column_becomes_wide():
    assert stretch(np.array([[10], [20]]), (2, 3)).tolist() == [
        [10, 10, 10],
        [20, 20, 20],
    ]


def test_a_single_number_fills_everything():
    assert stretch(np.array(5), (2, 2)).tolist() == [[5, 5], [5, 5]]
    assert stretch(np.array([[5]]), (3, 1, 2)).tolist() == [[[5, 5]]] * 3


def test_nothing_is_copied():
    row = np.array([1.0, 2.0])
    wide = stretch(row, (10**9, 2))
    assert np.shares_memory(row, wide) and wide.shape == (10**9, 2)
    row[1] = 7
    assert wide[123_456_789, 1] == 7


def test_the_stretched_axes_have_a_stride_of_0():
    assert stretch(np.zeros((3, 1)), (5, 3, 4)).strides == (0, 8, 0)


def test_a_shape_that_is_right_already():
    a = np.arange(6).reshape(2, 3)
    assert (
        np.array_equal(stretch(a, (2, 3)), a)
        and stretch(a, (2, 3)).strides == a.strides
    )


def test_lengths_that_do_not_fit():
    for shape, want in (
        ((2,), (3,)),
        ((4,), (4, 3)),
        ((2, 3), (3, 3)),
        ((3,), (1,)),
        ((2, 1), (2,)),
        ((3,), ()),
    ):
        with pytest.raises(ValueError):
            stretch(np.zeros(shape), want)


def test_a_view_keeps_its_own_strides():
    a = np.arange(12).reshape(3, 4)[::2, ::-1]
    assert np.array_equal(stretch(a, (2, 2, 4)), np.broadcast_to(a, (2, 2, 4)))


def test_an_axis_can_be_stretched_to_nothing():
    assert stretch(np.zeros((1, 3)), (0, 3)).shape == (0, 3)


def test_numpy_agrees_for_all_small_shapes():
    shapes = [s for n in range(4) for s in itertools.product((1, 2, 3), repeat=n)]
    for shape in shapes:
        a = np.arange(np.prod(shape, dtype=int)).reshape(shape)
        for want in shapes:
            try:
                right = np.broadcast_to(a, want)
            except ValueError:
                with pytest.raises(ValueError):
                    stretch(a, want)
            else:
                assert np.array_equal(stretch(a, want), right), (shape, want)
