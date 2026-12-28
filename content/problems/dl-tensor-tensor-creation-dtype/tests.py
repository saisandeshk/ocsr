import numpy as np

from _load import load_solution

_module = load_solution(__file__)
make_tensor, zeros, ones, arange = (
    _module.make_tensor,
    _module.zeros,
    _module.ones,
    _module.arange,
)


def same(got, want, dtype):
    """The same numbers in the same shape, and in this type."""
    assert got.dtype == dtype
    assert np.array_equal(got, want)


def test_floats_become_float32():
    same(make_tensor([0.5, 1.5]), [0.5, 1.5], np.float32)


def test_whole_numbers_stay_whole():
    same(make_tensor([3, 0, 7]), [3, 0, 7], np.int64)


def test_booleans_stay_booleans():
    same(make_tensor([True, False]), [True, False], np.bool_)


def test_one_float_makes_all_of_them_float32():
    same(make_tensor([[1, 2], [3, 4.5]]), [[1.0, 2.0], [3.0, 4.5]], np.float32)


def test_a_single_number_has_no_axes():
    result = make_tensor(2.5)
    assert result.shape == ()
    assert result.dtype == np.float32


def test_a_type_that_is_given_counts():
    same(make_tensor([1, 2], dtype=np.float64), [1.0, 2.0], np.float64)
    same(make_tensor([1, 0], dtype=np.bool_), [True, False], np.bool_)


def test_zeros_and_ones_are_float32():
    same(zeros((2, 3)), [[0, 0, 0], [0, 0, 0]], np.float32)
    same(ones((3, 1)), [[1], [1], [1]], np.float32)


def test_zeros_and_ones_in_another_type():
    same(zeros((2,), dtype=np.int64), [0, 0], np.int64)
    same(ones((2,), dtype=np.float64), [1, 1], np.float64)


def test_arange_over_whole_numbers():
    same(arange(0, 5), [0, 1, 2, 3, 4], np.int64)
    same(arange(10, 0, -4), [10, 6, 2], np.int64)


def test_arange_with_a_float_step():
    same(arange(0, 1, 0.25), [0.0, 0.25, 0.5, 0.75], np.float32)


def test_arange_in_another_type():
    same(arange(0, 10, 4, dtype=np.float32), [0.0, 4.0, 8.0], np.float32)


def test_no_digit_is_lost_on_the_way_to_float64():
    # 2**24 + 1 is the first whole number that float32 rounds.
    same(make_tensor([16777217.0], dtype=np.float64), [16777217.0], np.float64)
    same(make_tensor([16777217.0]), [16777216.0], np.float32)
