import ast
from pathlib import Path

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
sum_, mean_, max_ = _module.sum_, _module.mean_, _module.max_


def same(got, want):
    """These numbers, in this shape."""
    assert np.shape(got) == np.shape(want)
    assert np.allclose(got, want)


def test_a_sum_along_each_axis():
    a = np.array([[1, 2, 3], [4, 5, 6]])
    same(sum_(a, axis=0), [5, 7, 9])
    same(sum_(a, axis=1), [6, 15])


def test_a_sum_of_all_numbers():
    same(sum_(np.array([[1.0, 2.0], [3.0, 4.5]])), 10.5)


def test_a_mean_along_each_axis():
    a = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    same(mean_(a, axis=0), [2.5, 3.5, 4.5])
    same(mean_(a, axis=1), [2.0, 5.0])
    same(mean_(a), 3.5)


def test_the_largest_and_where_they_stand():
    values, indices = max_(np.array([[0.1, 2.0, 0.3], [1.5, 0.2, 0.9]]), axis=1)
    same(values, [2.0, 1.5])
    same(indices, [1, 0])
    assert np.issubdtype(indices.dtype, np.integer)


def test_the_largest_of_all_comes_alone():
    same(max_(np.array([[1.0, 9.0], [3.0, 4.0]])), 9.0)


def test_the_largest_of_negative_numbers():
    values, indices = max_(np.array([[-3.0, -1.0], [-2.0, -5.0]]), axis=0)
    same(values, [-2.0, -1.0])
    same(indices, [1, 0])


def test_among_equal_numbers_the_first_counts():
    same(max_(np.array([[1, 7, 7], [4, 4, 4]]), axis=1)[1], [1, 0])


@pytest.mark.parametrize("axis", [0, 1, 2, -1, -2, -3])
@pytest.mark.parametrize("keepdims", [False, True])
def test_three_axes_agree_with_numpy(axis, keepdims):
    a = np.random.default_rng(0).normal(size=(2, 3, 4))
    how = {"axis": axis, "keepdims": keepdims}
    same(sum_(a, **how), np.sum(a, **how))
    same(mean_(a, **how), np.mean(a, **how))
    values, indices = max_(a, **how)
    same(values, np.max(a, **how))
    same(indices, np.argmax(a, **how))


def test_all_axes_can_be_kept_with_length_one():
    same(sum_(np.ones((2, 3)), keepdims=True), [[6.0]])
    same(mean_(np.ones((2, 3)), keepdims=True), [[1.0]])


def test_booleans_are_counted():
    right = np.array([[True, True, False, True], [True, True, True, False]])
    same(sum_(right), 6)
    same(sum_(right, axis=0), [2, 2, 1, 1])
    same(mean_(right, axis=1), [0.75, 0.75])


def test_the_array_stays_as_it_was():
    a = np.array([[1.0, 2.0]])
    values, _ = max_(a, axis=0)
    sum_(a, axis=0)[0] = 9.0
    values[0] = 9.0
    assert np.array_equal(a, [[1.0, 2.0]])


def test_the_walk_along_the_axis_is_written_out():
    nodes = ast.walk(ast.parse(Path(_module.__file__).read_text()))
    ready = {
        "sum",
        "nansum",
        "mean",
        "nanmean",
        "average",
        "max",
        "amax",
        "nanmax",
        "argmax",
        "nanargmax",
        "reduce",
    }
    ready |= {
        "cumsum",
        "accumulate",
        "sort",
        "argsort",
        "einsum",
        "dot",
        "matmul",
        "tensordot",
    }
    used = {n.attr for n in nodes if isinstance(n, ast.Attribute)} & ready
    assert not used, (
        f"walk along the axis yourself, without {' and '.join(sorted(used))}"
    )
