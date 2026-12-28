import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
add, sub, mul, div, power = (
    _module.add,
    _module.sub,
    _module.mul,
    _module.div,
    _module.power,
)


def same(got, want, dtype):
    """These numbers in this shape, and in this type."""
    assert got.dtype == dtype
    assert got.shape == np.shape(want)
    assert np.allclose(got, want)


def test_whole_numbers_give_whole_numbers():
    a, b = np.array([5, 2]), np.array([3, 4])
    same(add(a, b), [8, 6], np.int64)
    same(sub(a, b), [2, -2], np.int64)
    same(mul(a, b), [15, 8], np.int64)
    same(power(a, b), [125, 16], np.int64)


def test_whole_numbers_are_divided_without_rounding_down():
    same(div(np.array([7, -7]), np.array([2, 2])), [3.5, -3.5], np.float32)


@pytest.mark.parametrize("dtype", [np.float16, np.float32, np.float64])
def test_a_float_and_a_whole_number_keep_the_type_of_the_float(dtype):
    x, n = np.array([0.5, 1.5], dtype=dtype), np.array([2, 3])
    same(add(x, n), [2.5, 4.5], dtype)
    same(sub(n, x), [1.5, 1.5], dtype)
    same(mul(n, x), [1.0, 4.5], dtype)
    same(div(x, n), [0.25, 0.5], dtype)
    same(power(x, n), [0.25, 3.375], dtype)


def test_of_two_floats_the_wider_one_counts():
    narrow, wide = np.array([0.5], dtype=np.float32), np.array([0.25], dtype=np.float64)
    same(add(narrow, wide), [0.75], np.float64)
    same(div(wide, narrow), [0.5], np.float64)
    same(mul(narrow, narrow), [0.25], np.float32)


def test_float64_keeps_its_digits():
    # 0.1 + 0.2 in float64. By way of float32 it would be off in the ninth digit.
    assert add(np.array([0.1]), np.array([0.2]))[0] == 0.30000000000000004


def test_a_single_number_goes_with_every_element():
    same(add(np.array([1, 2, 3]), 10), [11, 12, 13], np.int64)
    same(mul(np.array([0.5, 1.0], dtype=np.float32), 2), [1.0, 2.0], np.float32)


def test_a_row_and_a_column_broadcast():
    column, row = np.array([[10], [20]]), np.array([0.5, 1.0, 2.0], dtype=np.float32)
    same(mul(column, row), [[5.0, 10.0, 20.0], [10.0, 20.0, 40.0]], np.float32)


def test_the_inputs_stay_as_they_were():
    a, b = np.array([1, 2]), np.array([0.5, 0.5], dtype=np.float32)
    for f in (add, sub, mul, div, power):
        f(a, b)
    same(a, [1, 2], np.int64)
    same(b, [0.5, 0.5], np.float32)
