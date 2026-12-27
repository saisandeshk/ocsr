import time

import numpy as np
import pytest

from _load import load_solution

left_join = load_solution(__file__).left_join


def joined(*args, **kw):
    i, j = left_join(*args, **kw)
    return i.tolist(), j.tolist()


def test_one_partner_for_each_row():
    assert joined(["a", "b", "c"], ["c", "a", "b"]) == ([0, 1, 2], [1, 2, 0])


def test_a_row_without_a_partner_stays():
    assert joined([1, 2, 3], [2]) == ([0, 1, 2], [-1, 0, -1])


def test_a_repeated_key_on_the_right_repeats_the_row():
    assert joined(["x", "y"], ["y", "x", "y", "y"]) == ([0, 1, 1, 1], [1, 0, 2, 3])


def test_a_repeated_key_on_the_left_is_normal():
    assert joined(["x", "x"], ["x"]) == ([0, 1], [0, 0])
    assert joined(["x", "x"], ["x"], once=True) == ([0, 1], [0, 0])


def test_repeated_keys_on_both_sides_multiply():
    i, j = joined([0, 0, 0], [0, 0])
    assert i == [0, 0, 1, 1, 2, 2] and j == [0, 1, 0, 1, 0, 1]


def test_a_key_that_must_be_unique_is_checked():
    with pytest.raises(ValueError, match="77"):
        left_join([77, 1], [1, 77, 77], once=True)
    with pytest.raises(ValueError, match="77"):
        left_join([1], [1, 77, 77], once=True)


def test_rows_on_the_right_that_nobody_asks_for_are_dropped():
    assert joined(["a"], ["z", "a", "y"]) == ([0], [1])


def test_empty_tables_work():
    i, j = left_join([], [1, 2])
    assert i.shape == j.shape == (0,) and np.issubdtype(i.dtype, np.integer)
    assert joined([1, 2], []) == ([0, 1], [-1, -1])


def test_large_tables_are_joined_quickly():
    n = 60_000
    began = time.perf_counter()
    i, j = left_join(list(range(n)), list(range(n - 1, -1, -1)))
    assert time.perf_counter() - began < 2, "is the right table searched for each row?"
    assert np.array_equal(i, np.arange(n)) and np.array_equal(j, np.arange(n)[::-1])
