from _load import load_solution

mod = load_solution(__file__)
blocks_at_once, registers_left = mod.blocks_at_once, mod.registers_left

CHIP = {"blocks": 32, "threads": 2048, "registers": 65_536, "shared": 233_472}
SMALL = {"blocks": 8, "threads": 1000, "registers": 12_000, "shared": 50_000}


def test_the_number_of_threads_can_be_the_limit():
    assert (
        blocks_at_once(CHIP, 512, 8, 0) == 4 and blocks_at_once(SMALL, 300, 1, 0) == 3
    )


def test_tiny_blocks_are_limited_by_their_number():
    assert blocks_at_once(CHIP, 32, 8, 0) == 32


def test_the_registers_are_for_all_threads_together():
    assert [blocks_at_once(CHIP, 256, r, 0) for r in (32, 33, 64, 65, 129)] == [
        8,
        7,
        4,
        3,
        1,
    ]


def test_the_shared_memory_is_for_all_blocks_together():
    assert (
        blocks_at_once(SMALL, 100, 10, 12_500) == 4
        and blocks_at_once(SMALL, 100, 10, 12_501) == 3
    )


def test_what_is_not_needed_limits_nothing():
    assert blocks_at_once(SMALL, 100, 0, 0) == 8


def test_the_registers_that_cost_no_block():
    # Eight blocks of 256 threads share 65,536 registers: 32 for each.
    assert (
        registers_left(CHIP, 256, 16, 0) == 32
        and registers_left(CHIP, 256, 33, 0) == 36
    )


def test_registers_are_left_if_something_else_is_the_limit():
    # The shared memory lets 3 blocks of 100 threads in,
    # and 12,000 registers are there for them.
    assert registers_left(SMALL, 100, 10, 15_000) == 40


def test_one_register_more_than_that_costs_a_block():
    for chip in (CHIP, SMALL):
        for threads in (30, 64, 100, 128, 256):
            for registers in (1, 7, 20, 40):
                for shared in (0, 9_000):
                    n = blocks_at_once(chip, threads, registers, shared)
                    if n:
                        most = registers_left(chip, threads, registers, shared)
                        assert most >= registers
                        assert blocks_at_once(chip, threads, most, shared) == n
                        assert blocks_at_once(chip, threads, most + 1, shared) < n
