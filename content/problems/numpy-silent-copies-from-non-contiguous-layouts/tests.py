import itertools

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
collapse, view_strides = mod.collapse, mod.view_strides


def test_an_array_in_one_piece_becomes_one_axis():
    assert collapse((3, 4), (32, 8)) == ((12,), (8,)) and collapse(
        (2, 3, 4), (96, 32, 8)
    ) == ((24,), (8,))


def test_a_jump_keeps_axes_apart():
    assert collapse((4, 3), (8, 32)) == ((4, 3), (8, 32)) and collapse(
        (3, 2), (32, 8)
    ) == ((3, 2), (32, 8))
    # The last two axes lie behind each other, and between the rows
    # something was left out.
    assert collapse((5, 3, 4), (128, 32, 8)) == ((5, 12), (128, 8))


def test_axes_of_length_one_are_left_out():
    assert collapse((1, 3, 1, 4), (999, 32, 7, 8)) == ((12,), (8,)) and collapse(
        (1, 1), (8, 8)
    ) == ((), ())


def test_steps_backward_can_be_joined():
    a = np.arange(12)[::-1].reshape(3, 4)
    assert collapse(a.shape, a.strides) == ((12,), (-8,))
    b = np.arange(12).reshape(3, 4)[::-1]
    assert collapse(b.shape, b.strides) == ((3, 4), (-32, 8))


def test_a_transposed_array_can_be_cut_but_not_joined():
    assert view_strides((4, 3), (8, 32), (2, 2, 3)) == (16, 8, 32)
    assert (
        view_strides((4, 3), (8, 32), (12,)) is None
        and view_strides((4, 3), (8, 32), (6, 2)) is None
    )
    assert view_strides((4, 3), (8, 32), (2, 6)) is None


def test_ones_are_allowed_everywhere():
    got = view_strides((4, 3), (8, 32), (1, 4, 1, 3, 1))
    assert (got[1], got[3]) == (8, 32) and view_strides(
        (1, 1), (8, 8), (1, 1, 1)
    ) is not None
    assert view_strides((1, 6), (48, 8), (2, 3)) == (24, 8)


def every(n):
    """All shapes with n elements and up to four axes."""
    for k in range(1, 5):
        yield from (
            s
            for s in itertools.product([1, 2, 3, 4, 6, 12, 24], repeat=k)
            if np.prod(s) == n
        )


def test_it_says_what_numpy_does():
    base = np.arange(5 * 7 * 6 * 5)
    big = base.reshape(5, 7, 6, 5)
    cases = [
        big[:2, :3, :4, 0], big[:2, :3, :2, :2], big[0, :4, :6, 0].T, big[:3, 0, ::3, :4].transpose(2, 0, 1),
        base[:24].reshape(2, 3, 4), base[:48:2].reshape(4, 6), big[:4, :1, :6, :1], big[1:3, 3, ::-1, 1:3].transpose(1, 0, 2),
    ]  # fmt: skip
    seen = set()
    for a in cases:
        assert a.size == 24
        for shape in every(24):
            got = view_strides(a.shape, a.strides, shape)
            numpy = a.reshape(shape)
            shared = np.shares_memory(numpy, a)
            assert (got is not None) == shared, (a.shape, a.strides, shape)
            seen.add(shared)
            if shared:
                assert [s for s, n in zip(got, shape) if n > 1] == [
                    s for s, n in zip(numpy.strides, shape) if n > 1
                ]
    assert seen == {True, False}
