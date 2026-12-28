import numpy as np

from _load import load_solution

_module = load_solution(__file__)
block_table_lookup = _module.block_table_lookup
read_sequence = _module.read_sequence


def test_a_token_in_the_first_block():
    assert block_table_lookup([7, 3], 2, 4) == (7, 2)


def test_the_border_between_two_blocks():
    assert block_table_lookup([7, 3, 9], 3, 4) == (7, 3)
    assert block_table_lookup([7, 3, 9], 4, 4) == (3, 0)
    assert block_table_lookup([7, 3, 9], 11, 4) == (9, 3)


def test_blocks_of_one_token():
    assert [block_table_lookup([4, 1, 6], t, 1) for t in range(3)] == [
        (4, 0),
        (1, 0),
        (6, 0),
    ]


def test_a_text_that_ends_within_a_block():
    pool = np.arange(24).reshape(4, 3, 2)
    assert read_sequence(pool, [2, 0], 4).tolist() == [
        [12, 13],
        [14, 15],
        [16, 17],
        [0, 1],
    ]


def test_reading_agrees_with_looking_up_each_token():
    rng = np.random.default_rng(0)
    pool = rng.normal(size=(10, 4, 5))
    table = rng.permutation(10)[:6].tolist()
    for length in (1, 3, 4, 5, 23, 24):
        got = read_sequence(pool, table, length)
        assert got.shape == (length, 5)
        for t in range(length):
            block, place = block_table_lookup(table, t, 4)
            assert np.array_equal(got[t], pool[block, place])


def test_what_was_written_token_by_token_is_read_in_order():
    keys, pool, table = (
        np.random.default_rng(1).normal(size=(11, 3)),
        np.zeros((8, 4, 3)),
        [6, 1, 3],
    )
    for t, key in enumerate(keys):
        pool[block_table_lookup(table, t, 4)] = key
    assert np.array_equal(read_sequence(pool, table, 11), keys)


def test_a_text_without_tokens():
    assert read_sequence(np.zeros((3, 2, 5)), [1], 0).shape == (0, 5)
    assert read_sequence(np.zeros((3, 2, 5)), [], 0).shape == (0, 5)


def test_the_result_is_a_copy():
    pool, table = np.arange(12.0).reshape(3, 2, 2), [0, 1, 2]
    read_sequence(pool, table, 6)[:] = -1
    assert np.array_equal(pool, np.arange(12.0).reshape(3, 2, 2)) and table == [0, 1, 2]
