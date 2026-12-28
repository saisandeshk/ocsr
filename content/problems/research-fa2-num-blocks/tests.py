from _load import load_solution

_module = load_solution(__file__)
num_blocks = _module.num_blocks
units_by_head = _module.units_by_head
units_by_block = _module.units_by_block


def simulate(jobs, cores):
    """Hands out jobs of the given lengths in rounds,
    and adds up the longest of each round."""
    total = 0
    while jobs:
        total += max(jobs[:cores])
        jobs = jobs[cores:]
    return total


def test_rows_make_blocks():
    assert [num_blocks(n, 128) for n in (1, 127, 128, 129, 4096)] == [1, 1, 1, 2, 32]


def test_heads_that_fill_all_cores():
    assert units_by_head(2, 4, 100, 10, 8) == 10
    assert units_by_block(2, 4, 100, 10, 8) == 10


def test_one_head_on_many_cores():
    # 10 blocks. One core does them one after the other, or ten cores at once.
    assert units_by_head(1, 1, 100, 10, 50) == 10
    assert units_by_block(1, 1, 100, 10, 50) == 1


def test_one_head_too_many_needs_another_round():
    assert units_by_head(1, 8, 40, 10, 8) == 4
    assert units_by_head(1, 9, 40, 10, 8) == 8
    assert units_by_block(1, 9, 40, 10, 8) == 5


def test_a_smaller_last_block_takes_a_whole_unit():
    assert units_by_head(1, 3, 21, 10, 3) == 3
    assert units_by_block(1, 3, 21, 10, 4) == 3


def test_on_one_core_both_ways_take_the_same():
    assert units_by_head(3, 4, 50, 7, 1) == units_by_block(3, 4, 50, 7, 1) == 96


def test_it_agrees_with_handing_out_the_jobs():
    for batch, heads, n, block, cores in (
        (3, 5, 70, 16, 4),
        (1, 7, 33, 8, 10),
        (6, 2, 9, 9, 5),
        (4, 12, 1000, 64, 108),
    ):
        blocks = len(range(0, n, block))
        jobs = batch * heads
        assert units_by_head(batch, heads, n, block, cores) == simulate(
            [blocks] * jobs, cores
        )
        assert units_by_block(batch, heads, n, block, cores) == simulate(
            [1] * (jobs * blocks), cores
        )


def test_small_jobs_are_never_slower():
    for batch in range(1, 30):
        assert units_by_block(batch, 12, 2048, 128, 108) <= units_by_head(
            batch, 12, 2048, 128, 108
        )
