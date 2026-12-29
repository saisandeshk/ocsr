import time

import numpy as np

from _load import load_solution

mod = load_solution(__file__)
zones, z_order, to_read = mod.zones, mod.z_order, mod.to_read


def test_the_ends_of_each_block():
    low, high = zones(np.array([5, 2, 9, 4, 4, 4, 7, 1]), 3)
    assert low.tolist() == [2, 4, 1] and high.tolist() == [9, 4, 7]


def test_one_block_for_everything():
    low, high = zones(np.array([3, 8, 6]), 100)
    assert low.tolist() == [3] and high.tolist() == [8]


def test_the_bits_come_in_turns():
    x, y = np.array([0b101, 0b011, 0, 0b111]), np.array([0b000, 0b110, 0b001, 0b111])
    assert z_order(x, y, 3).tolist() == [0b010001, 0b101101, 0b000010, 0b111111]


def test_the_curve_through_a_small_square():
    y, x = np.divmod(np.arange(16), 4)
    square = z_order(x, y, 2).reshape(4, 4)
    assert square.tolist() == [
        [0, 1, 4, 5],
        [2, 3, 6, 7],
        [8, 9, 12, 13],
        [10, 11, 14, 15],
    ]


def test_small_types_and_many_bits():
    x, y = np.array([255, 1], np.uint8), np.array([255, 0], np.uint8)
    codes = z_order(x, y, 8)
    assert codes.tolist() == [2**16 - 1, 1] and codes.dtype == np.int64
    top = np.array([2**30], np.int32)
    assert z_order(top, top, 31).tolist() == [2**60 + 2**61]


def test_the_limits_belong_to_the_range():
    maps = {"a": (np.array([0, 10, 20]), np.array([9, 19, 29]))}
    assert to_read(maps, {"a": (9, 10)}).tolist() == [0, 1]
    assert to_read(maps, {"a": (12, 13)}).tolist() == [1]
    assert to_read(maps, {"a": (30, 99)}).tolist() == []
    assert to_read(maps, {}).tolist() == [0, 1, 2]


def test_every_column_can_rule_a_block_out():
    maps = {
        "a": (np.array([0, 0, 5]), np.array([4, 9, 9])),
        "b": (np.array([7, 0, 7]), np.array([9, 9, 9])),
    }
    assert to_read(maps, {"a": (0, 3), "b": (0, 3)}).tolist() == [1]
    assert to_read(maps, {"b": (0, 3)}).tolist() == [1]


def test_no_row_that_fits_is_ever_missed():
    rng = np.random.default_rng(1)
    for _ in range(50):
        n, size = int(rng.integers(1, 300)), int(rng.integers(1, 40))
        table = {name: rng.integers(0, 64, n) for name in "ab"}
        if rng.random() < 0.6:
            order = np.argsort(z_order(table["a"], table["b"], 6))
            table = {name: column[order] for name, column in table.items()}
        maps = {name: zones(column, size) for name, column in table.items()}
        limits = {name: tuple(sorted(rng.integers(0, 64, 2).tolist())) for name in "ab"}
        fits = np.all(
            [(l <= table[c]) & (table[c] <= h) for c, (l, h) in limits.items()], axis=0
        )
        blocks = to_read(maps, limits)
        assert set(np.flatnonzero(fits) // size) <= set(blocks.tolist())


def test_both_questions_read_about_the_root_of_all_blocks():
    rng = np.random.default_rng(2)
    a, b = rng.integers(0, 256, (2, 2**16))
    order = np.argsort(z_order(a, b, 8))
    maps = {"a": zones(a[order], 256), "b": zones(b[order], 256)}
    for name in "ab":
        assert 16 <= len(to_read(maps, {name: (100, 101)})) <= 36


def test_a_million_rows_take_no_loop_over_rows():
    rng = np.random.default_rng(3)
    a, b = rng.integers(0, 2**12, (2, 10**6))
    began = time.thread_time()
    zones(z_order(a, b, 12), 4096)
    assert time.thread_time() - began < 0.9
