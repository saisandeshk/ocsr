import ast
import inspect

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
row_offsets, packed_positions, packed_mask = (
    _module.row_offsets,
    _module.packed_positions,
    _module.packed_mask,
)


def test_offsets_by_hand():
    assert row_offsets(np.array([3, 1, 2])).tolist() == [0, 3, 4]
    assert row_offsets(np.array([5])).tolist() == [0]


def test_positions_start_again_in_each_text():
    assert packed_positions(np.array([3, 1, 2])).tolist() == [0, 1, 2, 0, 0, 1]


def test_a_mask_by_hand():
    want = [[1, 0, 0, 0], [1, 1, 0, 0], [0, 0, 1, 0], [0, 0, 1, 1]]
    got = packed_mask(np.array([2, 2]))
    assert got.dtype == bool and got.astype(int).tolist() == want


def test_one_text_has_the_plain_causal_mask():
    assert np.array_equal(
        packed_mask(np.array([5])), np.tril(np.ones((5, 5), dtype=bool))
    )
    assert packed_positions(np.array([5])).tolist() == [0, 1, 2, 3, 4]


def test_texts_without_a_word():
    lengths = np.array([0, 2, 0, 0, 1, 0])
    assert row_offsets(lengths).tolist() == [0, 0, 2, 2, 2, 3]
    assert packed_positions(lengths).tolist() == [0, 1, 0]
    assert packed_mask(lengths).astype(int).tolist() == [
        [1, 0, 0],
        [1, 1, 0],
        [0, 0, 1],
    ]


def test_nothing_at_all():
    empty = np.array([], dtype=int)
    assert row_offsets(empty).shape == (0,) and packed_positions(empty).shape == (0,)
    assert packed_mask(empty).shape == (0, 0)


def test_a_negative_length_is_refused():
    with pytest.raises(ValueError):
        row_offsets(np.array([2, -1, 3]))


def test_every_text_looks_as_if_it_were_alone():
    lengths = np.random.default_rng(0).integers(0, 6, size=12)
    mask, position = packed_mask(lengths), packed_positions(lengths)
    assert mask.shape == (lengths.sum(), lengths.sum())
    start = 0
    for n in lengths:
        here = slice(start, start + n)
        assert np.array_equal(mask[here, here], np.tril(np.ones((n, n), dtype=bool)))
        assert np.array_equal(position[here], np.arange(n))
        start += n
    # Nothing outside of these blocks is allowed.
    assert mask.sum() == sum(n * (n + 1) // 2 for n in lengths)


def test_the_number_of_visible_words_is_the_position_plus_one():
    lengths = np.array([4, 1, 7, 2])
    assert np.array_equal(
        packed_mask(lengths).sum(axis=1), packed_positions(lengths) + 1
    )


def test_no_loops_are_used():
    for f in (row_offsets, packed_positions, packed_mask):
        nodes = ast.walk(ast.parse(inspect.getsource(f)))
        assert not any(
            isinstance(n, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp))
            for n in nodes
        )


def test_the_lengths_stay_as_they_were():
    lengths = np.array([3, 1, 2])
    row_offsets(lengths), packed_positions(lengths), packed_mask(lengths)
    assert lengths.tolist() == [3, 1, 2]
