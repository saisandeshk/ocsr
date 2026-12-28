import itertools

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
strides_for = _module.strides_for
offset_of = _module.offset_of
is_contiguous = _module.is_contiguous


def test_the_last_axis_runs_fastest():
    assert strides_for((2, 3), 8) == (24, 8) and strides_for((4, 5, 6), 8) == (
        240,
        48,
        8,
    )


def test_in_fortran_order_the_first_one_does():
    assert strides_for((2, 3), 8, "F") == (8, 16) and strides_for(
        (4, 5, 6), 4, "F"
    ) == (4, 16, 80)


def test_one_axis_and_none():
    assert (
        strides_for((7,), 4) == (4,)
        and strides_for((), 8) == ()
        and strides_for((), 8, "F") == ()
    )


def test_strides_are_those_of_numpy():
    for shape in ((3, 4), (2, 3, 4, 5), (1, 6), (6, 1), (5,)):
        for dtype in (np.float64, np.int16):
            a = np.zeros(shape, dtype)
            assert strides_for(shape, a.itemsize) == a.strides
            assert (
                strides_for(shape, a.itemsize, "F")
                == np.zeros(shape, dtype, order="F").strides
            )


def test_the_place_of_an_element():
    assert (
        offset_of((1, 2), (24, 8)) == 40
        and offset_of((0, 0, 0), (9, 9, 9)) == 0
        and offset_of((), ()) == 0
    )


def test_the_place_is_where_numpy_has_it():
    a = np.arange(60).reshape(3, 4, 5)
    for part in (a, a.T, a[::2, 1:, ::2], np.asfortranarray(a)):
        start = part.__array_interface__["data"][0]
        for index in itertools.product(*map(range, part.shape)):
            at = part[tuple(slice(i, i + 1) for i in index)].__array_interface__[
                "data"
            ][0]
            assert offset_of(index, part.strides) == at - start


def test_side_by_side_or_with_gaps():
    a = np.zeros((4, 6))
    for part, want in (
        (a, True),
        (a[:, ::2], False),
        (a[1:3], True),
        (a[::2], False),
        (a.T, False),
        (a[:, :5], False),
    ):
        assert is_contiguous(part.shape, part.strides, 8) is want, part.strides


def test_an_axis_of_length_1_does_not_matter():
    assert is_contiguous((1, 5), (999, 8), 8) and is_contiguous((5, 1), (8, 999), 8)
    assert is_contiguous((3, 1, 2), (16, 777, 8), 8) and not is_contiguous(
        (3, 1, 2), (24, 777, 8), 8
    )


def test_no_elements_and_a_single_one():
    assert (
        is_contiguous((0, 5), (1, 1), 8)
        and is_contiguous((), (), 8)
        and is_contiguous((1, 1), (3, 5), 8)
    )


def test_the_result_agrees_with_the_flags_of_numpy():
    rng = np.random.default_rng(0)
    base = np.zeros((4, 3, 5))
    for _ in range(100):
        part = base[
            tuple(slice(rng.integers(0, 3), None, rng.integers(1, 3)) for _ in range(3))
        ]
        part = part.transpose(rng.permutation(3))
        assert is_contiguous(part.shape, part.strides, 8) == part.flags.c_contiguous
