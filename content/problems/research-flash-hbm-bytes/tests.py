import pytest
from _load import load_solution

_module = load_solution(__file__)
standard_bytes = _module.standard_bytes
tiled_bytes = _module.tiled_bytes


def test_the_three_steps_by_hand():
    # 3 tokens, 2 numbers each: matrices of 6, and scores and weights of 9.
    assert standard_bytes(3, 2, 1) == (6 + 6 + 9) + (9 + 9) + (9 + 6 + 6)


def test_the_tiled_way_by_hand():
    # 4 tokens in 2 blocks of queries: each block reads K and V, 8 numbers each.
    assert tiled_bytes(4, 2, 2, 1) == 8 + 2 * (8 + 8) + 8


def test_every_number_has_its_bytes():
    assert standard_bytes(10, 4, 4) == 4 * standard_bytes(10, 4, 1)
    assert tiled_bytes(10, 4, 5, 4) == 4 * tiled_bytes(10, 4, 5, 1)


def test_a_smaller_last_block_reads_all_keys_as_well():
    # 9 tokens in blocks of 4: 4 + 4 + 1 rows, three walks over K and V.
    assert tiled_bytes(9, 3, 4, 1) == 27 + 3 * (27 + 27) + 27


def test_one_block_for_all_queries_reads_everything_once():
    assert tiled_bytes(100, 8, 100, 2) == 4 * 800 * 2
    assert tiled_bytes(100, 8, 500, 2) == 4 * 800 * 2


def test_it_agrees_with_a_walk_over_the_blocks():
    n, d = 1000, 64
    for block in (1, 7, 64, 128, 999):
        moved = 0
        for start in range(0, n, block):
            rows = min(block, n - start)
            moved += rows * d + 2 * n * d + rows * d
        assert tiled_bytes(n, d, block, 2) == 2 * moved


def test_for_long_texts_the_gain_is_two_blocks_over_d():
    n = 1_000_000
    for d, block in ((64, 32), (64, 128), (128, 256)):
        assert standard_bytes(n, d, 2) / tiled_bytes(n, d, block, 2) == pytest.approx(
            2 * block / d, rel=1e-3
        )


def test_exact_whole_numbers_for_large_sizes():
    n = 10**8 + 1
    assert standard_bytes(n, 64, 2) == 8 * n * n + 512 * n
    assert type(tiled_bytes(n, 64, 128, 2)) is int
