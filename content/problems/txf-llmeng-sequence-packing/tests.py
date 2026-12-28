import random

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
pack, positions, visible = mod.pack, mod.positions, mod.visible


def some(count, longest, seed=0):
    rng = random.Random(seed)
    return [
        [rng.randint(1, 99) for _ in range(rng.randint(1, longest))]
        for _ in range(count)
    ]


def test_a_text_that_fits_exactly_fills_a_row():
    tokens, owner = pack([[1, 2, 3]], length=3)
    assert tokens.tolist() == [[1, 2, 3]] and owner.tolist() == [[0, 0, 0]]


def test_the_first_row_with_room_is_taken():
    tokens, owner = pack([[1] * 3, [2] * 4, [3] * 2, [4]], length=5, pad=9)
    assert tokens.tolist() == [[1, 1, 1, 3, 3], [2, 2, 2, 2, 4]] and owner.tolist() == [
        [0, 0, 0, 2, 2],
        [1, 1, 1, 1, 3],
    ]


def test_the_rest_of_a_row_is_padding():
    tokens, owner = pack([[7, 8]], length=4, pad=5)
    assert tokens.tolist() == [[7, 8, 5, 5]] and owner.tolist() == [[0, 0, -1, -1]]


def test_a_text_that_is_too_long_is_cut_off():
    tokens, _ = pack([[1, 2, 3, 4, 5], [6]], length=3)
    assert tokens.tolist() == [[1, 2, 3], [6, 0, 0]]


def test_every_text_can_be_found_again():
    texts = some(60, 20)
    tokens, owner = pack(texts, length=24)
    assert tokens.shape == owner.shape and np.issubdtype(tokens.dtype, np.integer)
    for i, text in enumerate(texts):
        assert (
            tokens[owner == i].tolist() == text
            and len(np.unique(np.nonzero(owner == i)[0])) == 1
        )


def test_positions_start_again_with_each_text():
    owner = np.array([[0, 0, 0, 4, 4, -1], [1, 2, 2, 2, -1, -1]])
    assert positions(owner).tolist() == [[0, 1, 2, 0, 1, 0], [0, 0, 1, 2, 0, 0]]


def test_no_text_sees_another_one_or_the_future():
    _, owner = pack(some(12, 6, seed=1), length=10)
    got = visible(owner)
    for r, i, j in np.ndindex(got.shape):
        assert got[r, i, j] == (
            owner[r, i] >= 0 and owner[r, i] == owner[r, j] and j <= i
        )


def test_padding_sees_nothing_and_is_not_seen():
    got = visible(np.array([[0, -1, -1]]))
    assert got.dtype == bool and got.astype(int).tolist() == [
        [[1, 0, 0], [0, 0, 0], [0, 0, 0]]
    ]


def test_packing_leaves_little_empty():
    _, owner = pack(some(500, 60, seed=2), length=256)
    assert (owner[:-1] >= 0).mean() > 0.95
