import ast
import itertools
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
reshape, permute, transpose = _module.reshape, _module.permute, _module.transpose


def test_reshape_keeps_the_order():
    assert np.array_equal(
        reshape(np.array([[1, 2, 3], [4, 5, 6]]), (3, 2)), [[1, 2], [3, 4], [5, 6]]
    )


def test_reshape_finds_the_missing_length():
    assert np.array_equal(reshape(np.arange(6), (2, -1)), [[0, 1, 2], [3, 4, 5]])


def test_transpose_turns_rows_into_columns():
    assert np.array_equal(
        transpose(np.array([[1, 2, 3], [4, 5, 6]]), 0, 1), [[1, 4], [2, 5], [3, 6]]
    )


def test_permute_puts_the_last_axis_first():
    a = np.array([[[1, 2, 3], [4, 5, 6]]])  # (1, 2, 3)
    assert np.array_equal(permute(a, (2, 0, 1)), [[[1, 4]], [[2, 5]], [[3, 6]]])


def test_every_order_of_four_axes():
    a = np.random.default_rng(0).normal(size=(2, 3, 4, 5))
    for dims in itertools.permutations(range(4)):
        assert np.array_equal(permute(a, dims), np.transpose(a, dims)), f"dims = {dims}"


def test_transpose_leaves_the_other_axes_in_place():
    a = np.arange(120).reshape(2, 3, 4, 5)
    result = transpose(a, 0, 2)
    assert result.shape == (4, 3, 2, 5)
    assert np.array_equal(result, np.swapaxes(a, 0, 2))


def test_axes_may_be_counted_from_the_end():
    a = np.arange(24).reshape(2, 3, 4)
    assert np.array_equal(transpose(a, -2, -1), np.swapaxes(a, 1, 2))
    assert np.array_equal(transpose(a, -1, 0), np.swapaxes(a, 0, 2))
    assert np.array_equal(permute(a, (-1, 0, -2)), np.transpose(a, (2, 0, 1)))


def test_an_axis_with_itself_changes_nothing():
    a = np.arange(6).reshape(2, 3)
    assert np.array_equal(transpose(a, 1, 1), a)


def test_a_slice_and_a_transposed_array_work_as_well():
    a = np.arange(24).reshape(4, 6)
    for view in (a[1:, ::2], a.T, a[::-1]):
        assert np.array_equal(transpose(view, 0, 1), view.T)


def test_the_array_stays_as_it_was():
    a = np.arange(6).reshape(2, 3)
    transpose(a, 0, 1)
    permute(a, (1, 0))
    assert np.array_equal(a, [[0, 1, 2], [3, 4, 5]])


def test_the_positions_are_counted_and_not_left_to_numpy():
    ready = {
        "transpose",
        "permute_dims",
        "matrix_transpose",
        "swapaxes",
        "moveaxis",
        "rollaxis",
        "einsum",
        "T",
        "mT",
    }
    nodes = ast.walk(ast.parse(Path(_module.__file__).read_text()))
    used = {n.attr for n in nodes if isinstance(n, ast.Attribute)} & ready
    assert not used, f"find the elements yourself, without {' and '.join(sorted(used))}"
