import numpy as np

from _load import load_solution

_module = load_solution(__file__)
basic_slice, boolean_mask = _module.basic_slice, _module.boolean_mask
fancy_index, is_a_view_of = _module.fancy_index, _module.is_a_view_of


def test_a_slice_leaves_out_its_end():
    assert np.array_equal(basic_slice(np.arange(10), 2, 5), [2, 3, 4])


def test_a_mask_keeps_the_rows_that_are_true():
    a = np.array([[1, 2], [3, 4], [5, 6]])
    assert np.array_equal(
        boolean_mask(a, np.array([True, False, True])), [[1, 2], [5, 6]]
    )


def test_indices_choose_the_order_and_may_repeat():
    a = np.array([[1, 2], [3, 4], [5, 6]])
    assert np.array_equal(
        fancy_index(a, np.array([1, 0, 1, -1])), [[3, 4], [1, 2], [3, 4], [5, 6]]
    )


def test_writing_into_a_slice_changes_the_array():
    a = np.arange(6)
    basic_slice(a, 1, 4)[0] = 99
    assert np.array_equal(a, [0, 99, 2, 3, 4, 5])


def test_writing_into_the_other_two_does_not():
    a = np.arange(6)
    boolean_mask(a, a > 2)[0] = 99
    fancy_index(a, np.array([1, 2]))[0] = 99
    assert np.array_equal(a, np.arange(6))


def test_a_slice_is_a_view_and_the_others_are_not():
    a = np.arange(10)
    assert is_a_view_of(basic_slice(a, 2, 5), a) is True
    assert is_a_view_of(boolean_mask(a, a > 2), a) is False
    assert is_a_view_of(fancy_index(a, np.array([2, 3, 4])), a) is False


def test_a_window_onto_a_window():
    # The base of both is the array of 12, so child.base is not parent.
    parent = np.arange(12).reshape(3, 4)
    assert is_a_view_of(parent[1:], parent) is True
    assert is_a_view_of(parent.T, parent) is True


def test_two_halves_of_one_array_share_nothing():
    a = np.arange(10)
    assert is_a_view_of(a[:5], a[5:]) is False
    assert is_a_view_of(a[:6], a[5:]) is True


def test_two_arrays_of_equal_numbers_are_strangers():
    assert is_a_view_of(np.arange(4), np.arange(4)) is False
