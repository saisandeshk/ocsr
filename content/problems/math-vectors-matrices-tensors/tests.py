import numpy as np

from _load import load_solution

_module = load_solution(__file__)
place = _module.place
index_at = _module.index_at


def test_a_vector_lies_as_it_is():
    assert [place((i,), (4,)) for i in range(4)] == [0, 1, 2, 3]
    assert index_at(3, (4,)) == (3,)


def test_a_matrix_lies_row_after_row():
    assert [place(i, (2, 3)) for i in ((0, 0), (0, 2), (1, 0), (1, 2))] == [0, 2, 3, 5]
    assert [index_at(at, (2, 3)) for at in (0, 2, 3, 5)] == [
        (0, 0),
        (0, 2),
        (1, 0),
        (1, 2),
    ]


def test_three_axes_by_hand():
    # 1 block of 12, 2 rows of 4 and 3 more.
    assert place((1, 2, 3), (2, 3, 4)) == 23 and place((1, 0, 2), (5, 3, 4)) == 14
    assert index_at(14, (5, 3, 4)) == (1, 0, 2)


def test_agrees_with_numpy_everywhere():
    for shape in ((6,), (3, 5), (5, 3), (2, 3, 4), (4, 1, 3), (2, 3, 2, 5)):
        for at, index in enumerate(np.ndindex(shape)):
            assert place(index, shape) == at, (index, shape)
            assert index_at(at, shape) == index, (at, shape)


def test_a_single_number_has_no_axes():
    assert place((), ()) == 0 and index_at(0, ()) == ()


def test_the_first_length_changes_no_place():
    assert place((1, 2, 3), (2, 3, 4)) == place((1, 2, 3), (100, 3, 4))


def test_a_tensor_that_is_far_too_large_to_build():
    shape = (10**6, 3, 4096, 4096)
    at = place((999_999, 2, 4095, 4095), shape)
    assert at == 10**6 * 3 * 4096 * 4096 - 1 and index_at(at, shape) == (
        999_999,
        2,
        4095,
        4095,
    )
