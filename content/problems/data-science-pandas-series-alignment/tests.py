import numpy as np

from _load import load_solution

align = load_solution(__file__).align


def same(got, want):
    return got.dtype == float and np.array_equal(
        got, np.array(want, dtype=float), equal_nan=True
    )


def test_the_order_of_the_two_sides_does_not_matter():
    labels, x, y = align({"b": 2.0, "a": 1.0}, {"a": 10.0, "b": 20.0})
    assert labels == ["a", "b"] and same(x, [1, 2]) and same(y, [10, 20])


def test_a_missing_label_is_a_gap():
    labels, x, y = align({"a": 1.0, "c": 3.0}, {"b": 5.0, "c": 7.0})
    assert (
        labels == ["a", "b", "c"]
        and same(x, [1, np.nan, 3])
        and same(y, [np.nan, 5, 7])
    )


def test_each_label_stands_once():
    labels, x, y = align({"k": 0.0}, {"k": 0.0})
    assert labels == ["k"] and x.shape == y.shape == (1,)


def test_a_zero_is_a_number_and_no_gap():
    _, x, y = align({"a": 0.0}, {"a": 4.0, "b": 0.0})
    assert same(x, [0, np.nan]) and same(y, [4, 0])


def test_integers_become_floats():
    _, x, y = align({"a": 1}, {"a": 2})
    assert same(x, [1]) and same(y, [2])


def test_one_side_may_be_empty():
    labels, x, y = align({}, {"b": 1.0, "a": 2.0})
    assert labels == ["a", "b"] and same(x, [np.nan, np.nan]) and same(y, [2, 1])
    labels, x, y = align({}, {})
    assert labels == [] and same(x, []) and same(y, [])


def test_the_dictionaries_are_not_changed():
    a, b = {"z": 1.0}, {"y": 2.0}
    align(a, b)
    assert a == {"z": 1.0} and b == {"y": 2.0}
