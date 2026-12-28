import numpy as np

from _load import load_solution

_module = load_solution(__file__)
partition_bounds = _module.partition_bounds
owner_of = _module.owner_of


def test_a_division_without_a_rest():
    assert [partition_bounds(12, 3, r) for r in range(3)] == [(0, 4), (4, 8), (8, 12)]
    assert [owner_of(i, 12, 3) for i in (0, 3, 4, 7, 8, 11)] == [0, 0, 1, 1, 2, 2]


def test_the_first_ranks_take_the_rest():
    assert [partition_bounds(11, 4, r) for r in range(4)] == [
        (0, 3),
        (3, 6),
        (6, 9),
        (9, 11),
    ]
    assert [owner_of(i, 11, 4) for i in (2, 3, 8, 9, 10)] == [0, 1, 2, 3, 3]


def test_a_single_rank_has_everything():
    assert partition_bounds(7, 1, 0) == (0, 7) and owner_of(6, 7, 1) == 0


def test_more_ranks_than_numbers():
    assert [partition_bounds(2, 5, r) for r in range(5)] == [
        (0, 1),
        (1, 2),
        (2, 2),
        (2, 2),
        (2, 2),
    ]
    assert [owner_of(i, 2, 5) for i in range(2)] == [0, 1]


def test_nothing_to_spread():
    assert [partition_bounds(0, 3, r) for r in range(3)] == [(0, 0)] * 3


def test_it_agrees_with_array_split():
    for total in range(0, 40):
        for N in range(1, 12):
            pieces = np.array_split(np.arange(total), N)
            for rank, piece in enumerate(pieces):
                start, end = partition_bounds(total, N, rank)
                assert list(range(start, end)) == piece.tolist(), (total, N, rank)
                assert all(owner_of(int(i), total, N) == rank for i in piece), (
                    total,
                    N,
                    rank,
                )


def test_billions_are_no_trouble():
    total, N = 70_000_000_003, 1024
    start, end = partition_bounds(total, N, 777)
    assert (start, end) == (777 * 68359375 + 3, 778 * 68359375 + 3)
    assert owner_of(start, total, N) == 777 and owner_of(end, total, N) == 778
    assert owner_of(start - 1, total, N) == 776


def test_beyond_what_a_float_can_hold():
    total = 2**62 + 1
    assert partition_bounds(total, 2, 1) == (2**61 + 1, 2**62 + 1)
    assert owner_of(2**61, total, 2) == 0 and owner_of(2**61 + 1, total, 2) == 1
    assert all(
        type(v) is int for v in (*partition_bounds(total, 2, 0), owner_of(5, total, 2))
    )
