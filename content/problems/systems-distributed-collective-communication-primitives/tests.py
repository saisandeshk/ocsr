import numpy as np
from solution import (
    all_gather,
    all_reduce,
    all_to_all,
    broadcast,
    reduce_scatter,
    scatter,
)

rng = np.random.default_rng(0)


def same(got, want):
    assert len(got) == len(want)
    for a, b in zip(got, want):
        np.testing.assert_allclose(a, b)


def test_everyone_gets_the_array_of_the_root():
    x = rng.normal(size=(2, 3))
    same(broadcast([None, x, None], root=1), [x, x, x])


def test_everyone_gets_a_piece_of_the_root():
    x = np.arange(12).reshape(6, 2)
    same(scatter([None, None, x], root=2), [x[:2], x[2:4], x[4:]])


def test_the_pieces_come_together_in_the_order_of_the_ranks():
    pieces = [np.array([1, 2]), np.array([3]), np.array([4, 5, 6])]
    same(all_gather(pieces), [np.arange(1, 7)] * 3)


def test_the_sum_goes_to_everyone():
    arrays = [rng.normal(size=(4, 2)) for _ in range(4)]
    same(all_reduce(arrays), [np.sum(arrays, axis=0)] * 4)


def test_the_sum_can_be_shared_out():
    arrays = [rng.normal(size=6) for _ in range(3)]
    total = np.sum(arrays, axis=0)
    same(reduce_scatter(arrays), [total[:2], total[2:4], total[4:]])


def test_every_rank_sends_a_piece_to_every_rank():
    same(all_to_all([np.array([1, 2]), np.array([3, 4])]), [[1, 3], [2, 4]])
    arrays = [rng.normal(size=(6, 2)) for _ in range(3)]
    same(all_to_all(all_to_all(arrays)), arrays)


def test_two_patterns_make_a_third():
    arrays = [rng.normal(size=8) for _ in range(4)]
    same(all_gather(reduce_scatter(arrays)), all_reduce(arrays))


def test_a_single_rank_talks_to_itself():
    x = [rng.normal(size=3)]
    for f in (
        all_gather,
        all_reduce,
        reduce_scatter,
        all_to_all,
        lambda a: broadcast(a, 0),
        lambda a: scatter(a, 0),
    ):
        same(f(x), x)


def test_every_rank_has_memory_of_its_own():
    for f in (
        all_gather,
        all_reduce,
        reduce_scatter,
        all_to_all,
        lambda a: broadcast(a, 0),
        lambda a: scatter(a, 0),
    ):
        arrays = [np.zeros(4), np.zeros(4)]
        got = f(arrays)
        got[0] += 1
        assert not got[1].any()
        assert not arrays[0].any() and not arrays[1].any()
