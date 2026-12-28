import itertools
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
broadcast_shapes = _module.broadcast_shapes


def test_equal_shapes_stay():
    assert broadcast_shapes((3, 4), (3, 4)) == (3, 4)


def test_a_length_of_one_is_stretched():
    assert broadcast_shapes((3, 1), (3, 4)) == (3, 4)
    assert broadcast_shapes((3, 4), (1, 4)) == (3, 4)


def test_both_can_be_stretched():
    assert broadcast_shapes((3, 1), (1, 4)) == (3, 4)


def test_a_bias_fits_each_row_of_a_batch():
    assert broadcast_shapes((64, 10), (10,)) == (64, 10)
    assert broadcast_shapes((10,), (64, 10)) == (64, 10)


def test_shapes_are_lined_up_at_the_end():
    # Lined up at the front, the two 3s would meet.
    assert broadcast_shapes((3, 4), (3,)) is None


def test_other_lengths_do_not_fit():
    assert broadcast_shapes((2, 3), (3, 2)) is None
    assert broadcast_shapes((8, 4, 5), (2, 5)) is None


def test_a_single_number_fits_everything():
    assert broadcast_shapes((), (3, 4)) == (3, 4)
    assert broadcast_shapes((), ()) == ()


def test_four_axes_at_once():
    assert broadcast_shapes((8, 1, 6, 1), (7, 1, 5)) == (8, 7, 6, 5)


def test_an_empty_batch_stays_empty():
    assert broadcast_shapes((1, 10), (0, 10)) == (0, 10)
    assert broadcast_shapes((0,), (2,)) is None


def test_it_agrees_with_numpy_on_all_small_shapes():
    shapes = [s for n in range(4) for s in itertools.product((0, 1, 2, 3), repeat=n)]
    for a, b in itertools.product(shapes, repeat=2):
        try:
            want = np.broadcast_shapes(a, b)
        except ValueError:
            want = None
        assert broadcast_shapes(a, b) == want, f"{a} and {b}"


def test_the_rule_is_written_out():
    assert "numpy" not in Path(_module.__file__).read_text(), (
        "write the rule yourself, without NumPy"
    )
