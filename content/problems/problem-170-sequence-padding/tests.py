import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
pad_batch, real_mask, positions = (
    _module.pad_batch,
    _module.real_mask,
    _module.positions,
)

BATCH = [[12, 7, 5], [31], [], [8, 9]]


def test_filler_on_the_right():
    padded, lengths = pad_batch(BATCH)
    assert padded.tolist() == [[12, 7, 5], [31, 0, 0], [0, 0, 0], [8, 9, 0]]
    assert lengths.tolist() == [3, 1, 0, 2]


def test_filler_on_the_left():
    padded, lengths = pad_batch(BATCH, pad_value=-1, side="left")
    assert padded.tolist() == [[12, 7, 5], [-1, -1, 31], [-1, -1, -1], [-1, 8, 9]]
    assert lengths.tolist() == [3, 1, 0, 2]


def test_the_result_can_be_used_as_token_ids():
    for sequences in (BATCH, [[]], [[], []]):
        padded, lengths = pad_batch(sequences)
        assert np.issubdtype(padded.dtype, np.integer) and np.issubdtype(
            lengths.dtype, np.integer
        )


def test_masks_by_hand():
    lengths = np.array([2, 0, 3])
    assert real_mask(lengths, 3).astype(int).tolist() == [
        [1, 1, 0],
        [0, 0, 0],
        [1, 1, 1],
    ]
    assert real_mask(lengths, 3, side="left").astype(int).tolist() == [
        [0, 1, 1],
        [0, 0, 0],
        [1, 1, 1],
    ]
    assert real_mask(lengths, 3).dtype == bool


def test_a_width_that_is_larger_than_the_longest_text():
    assert real_mask(np.array([1, 2]), 4).astype(int).tolist() == [
        [1, 0, 0, 0],
        [1, 1, 0, 0],
    ]
    assert real_mask(np.array([1, 2]), 4, side="left").astype(int).tolist() == [
        [0, 0, 0, 1],
        [0, 0, 1, 1],
    ]


def test_positions_by_hand():
    lengths = np.array([2, 0, 3])
    assert positions(lengths, 4).tolist() == [[0, 1, 0, 0], [0, 0, 0, 0], [0, 1, 2, 0]]
    assert positions(lengths, 4, side="left").tolist() == [
        [0, 0, 0, 1],
        [0, 0, 0, 0],
        [0, 0, 1, 2],
    ]


def test_a_filler_that_is_a_real_token_too():
    for side in ("right", "left"):
        padded, lengths = pad_batch([[5, 5], [5]], pad_value=5, side=side)
        assert (
            padded.tolist() == [[5, 5], [5, 5]]
            and real_mask(lengths, 2, side).sum() == 3
        )


def test_every_text_can_be_taken_out_again():
    rng = np.random.default_rng(0)
    batch = [rng.integers(0, 9, size=n).tolist() for n in (4, 0, 7, 1, 7)]
    for side in ("right", "left"):
        padded, lengths = pad_batch(batch, side=side)
        mask, place = real_mask(lengths, 7, side), positions(lengths, 7, side)
        assert padded.shape == (5, 7)
        assert [row[m].tolist() for row, m in zip(padded, mask)] == batch
        assert [row[m].tolist() for row, m in zip(place, mask)] == [
            list(range(len(text))) for text in batch
        ]


def test_a_batch_without_texts():
    padded, lengths = pad_batch([])
    assert padded.shape == (0, 0) and lengths.shape == (0,)


def test_masks_and_positions_need_no_loop():
    for f in (real_mask, positions):
        nodes = ast.walk(ast.parse(inspect.getsource(f)))
        assert not any(
            isinstance(n, (ast.For, ast.While, ast.ListComp, ast.GeneratorExp))
            for n in nodes
        )


def test_the_texts_stay_as_they_were():
    batch = [[1, 2], [3]]
    pad_batch(batch, side="left")
    assert batch == [[1, 2], [3]]
