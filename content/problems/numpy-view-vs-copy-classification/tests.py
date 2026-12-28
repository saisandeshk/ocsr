import numpy as np

from _load import load_solution

is_copy = load_solution(__file__).is_copy


class Key:
    def __getitem__(self, key):
        return key


KEY = Key()


def test_slices_give_a_view():
    for key in (KEY[2:5], KEY[::2], KEY[::-1], KEY[:], KEY[1:, :2]):
        assert is_copy(key) is False, key


def test_lists_and_arrays_give_a_copy():
    for key in (
        KEY[[2, 3]],
        KEY[np.array([0, 1])],
        KEY[[]],
        KEY[np.arange(4).reshape(2, 2)],
    ):
        assert is_copy(key) is True, key


def test_masks_give_a_copy():
    assert (
        is_copy(KEY[np.array([True, False])]) is True
        and is_copy(KEY[[True, False]]) is True
    )


def test_whole_numbers_give_no_copy():
    assert (
        is_copy(KEY[3]) is False
        and is_copy(KEY[-1, 2]) is False
        and is_copy(KEY[np.int64(3)]) is False
    )


def test_new_axes_and_the_ellipsis_give_a_view():
    assert (
        is_copy(KEY[None]) is False
        and is_copy(KEY[..., None]) is False
        and is_copy(KEY[...]) is False
    )


def test_one_list_among_slices_is_enough():
    assert (
        is_copy(KEY[:, [0, 1]]) is True
        and is_copy(KEY[[0], 1:]) is True
        and is_copy(KEY[0, ..., [1]]) is True
    )


def test_true_is_no_number_here():
    assert is_copy(KEY[True]) is True and is_copy(KEY[0, False]) is True


def test_an_empty_tuple_picks_everything():
    assert is_copy(()) is False


def test_numpy_itself_agrees():
    a = np.arange(60).reshape(3, 4, 5)
    keys = [
        KEY[1:], KEY[1], KEY[:, 1:3], KEY[..., 0], KEY[None, :, 2], KEY[::-1, ::2], KEY[()],
        KEY[[0, 2]], KEY[:, [1]], KEY[a[:, 0, 0] > 5], KEY[0, [1, 2], 1:], KEY[a > 7], KEY[True],
    ]  # fmt: skip
    for key in keys:
        assert is_copy(key) == (not np.shares_memory(a, a[key])), key
