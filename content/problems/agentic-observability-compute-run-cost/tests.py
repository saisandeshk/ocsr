import pytest

from _load import load_solution

mod = load_solution(__file__)
costs, affordable = mod.costs, mod.affordable
M = 1_000_000


def test_one_step_reads_and_writes():
    assert costs([(M, 2 * M)], 3, 15) == pytest.approx([33]) and costs([], 3, 15) == []


def test_the_next_step_reads_everything_again():
    # The second reads 1 + 2 + 4 million, the third 1 + 2 + 4 + 8 + 16.
    got = costs([(M, 2 * M), (4 * M, 8 * M), (16 * M, 0)], 1, 0)
    assert got == pytest.approx([1, 7, 31])


def test_the_cache_knows_what_the_last_step_has_read():
    # Known are 1 million in the second step, and 7 million in the third.
    got = costs([(M, 2 * M), (4 * M, 8 * M), (16 * M, 0)], 1, 0, cached=0.1)
    assert got == pytest.approx([1, 0.1 + 6, 0.7 + 24])


def test_a_cache_that_costs_nothing_is_not_no_cache():
    assert costs([(M, 0), (M, 0)], 2, 0, cached=0) == pytest.approx([2, 2])
    assert costs([(M, 0), (M, 0)], 2, 0) == pytest.approx([2, 4])


def test_written_tokens_have_their_own_price():
    assert costs([(0, M), (0, M)], 1, 5, cached=0.5) == pytest.approx([5, 1 + 5])


def test_how_many_steps_fit():
    # They cost 1, 2, 3, 4 dollars.
    assert [affordable(b, (M, 0), 1, 1) for b in (0.5, 1.5, 3.5, 9.5, 10.5)] == [
        0,
        1,
        2,
        3,
        4,
    ]


def test_both_functions_agree():
    for cached in (None, 0.5):
        n = affordable(3.3, (1500, 200), 4, 20, cached)
        assert sum(costs([(1500, 200)] * n, 4, 20, cached)) <= 3.3
        assert sum(costs([(1500, 200)] * (n + 1), 4, 20, cached)) > 3.3


def test_four_times_the_money_buys_twice_the_steps():
    a, b = (affordable(x, (2000, 300), 5, 25) for x in (10, 40))
    assert b / a == pytest.approx(2, rel=0.05)
