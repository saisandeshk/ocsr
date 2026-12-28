import math

import pytest

from _load import load_solution

mod = load_solution(__file__)
registers, work_per_load, best_block = mod.registers, mod.work_per_load, mod.best_block


def test_the_registers_of_a_block():
    assert (
        registers(1, 1) == 3
        and registers(2, 6) == 15
        and registers(3, 4) == 16
        and registers(4, 3) == 17
    )


def test_the_work_per_load():
    assert (
        work_per_load(1, 1) == 0.5
        and work_per_load(2, 2) == 1
        and math.isclose(work_per_load(2, 6), 1.5)
    )


def test_the_best_block_for_two_processors():
    assert best_block(16, 10) == (3, 4) and best_block(32, 8) == (5, 5)


def test_equally_good_blocks_take_the_one_with_fewer_vectors():
    # Both 3 x 4 and 4 x 3 fit into 17 registers,
    # and both do 12 / 7 of an operation per load.
    assert work_per_load(3, 4) == work_per_load(4, 3) and registers(4, 3) == 17
    assert best_block(17, 1) == (3, 4)


def test_the_delay_rules_out_small_blocks():
    # 3 x 4 has 12 vectors. With 13 or more, only one vector by 13 or 14 columns fits.
    assert best_block(16, 12) == (3, 4) and best_block(16, 13) == best_block(
        16, 14
    ) == (1, 14)


def test_every_answer_is_the_best_that_fits():
    for count in range(4, 34):
        for delay in (1, 5, 10):
            if delay > count - 2:
                continue
            fits = [
                (v, n)
                for v in range(1, 34)
                for n in range(1, 34)
                if v * n + v + 1 <= count and v * n >= delay
            ]
            got = best_block(count, delay)
            assert got in fits
            assert all(
                work_per_load(*got) >= work_per_load(*other) - 1e-12 for other in fits
            )


def test_a_wish_that_cannot_be_met_is_refused():
    with pytest.raises(ValueError):
        best_block(8, 10)
    with pytest.raises(ValueError):
        best_block(2, 1)
