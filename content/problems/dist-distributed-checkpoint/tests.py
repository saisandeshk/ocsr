import numpy as np

from _load import load_solution

_module = load_solution(__file__)
read_plan = _module.read_plan
load_shard = _module.load_shard


def test_the_same_number_of_gpus_reads_its_own_file():
    assert [read_plan(10, 3, 3, r) for r in range(3)] == [
        [(0, 0, 4)],
        [(1, 0, 3)],
        [(2, 0, 3)],
    ]


def test_one_gpu_reads_everything():
    assert read_plan(7, 3, 1, 0) == [(0, 0, 3), (1, 0, 2), (2, 0, 2)]


def test_more_gpus_share_a_file():
    assert [read_plan(8, 2, 4, r) for r in range(4)] == [
        [(0, 0, 2)],
        [(0, 2, 4)],
        [(1, 0, 2)],
        [(1, 2, 4)],
    ]


def test_a_range_that_lies_in_two_files():
    # Before: 0 to 3, 4 to 7, 8 to 11. Now: 0 to 5 and 6 to 11.
    assert read_plan(12, 3, 2, 0) == [(0, 0, 4), (1, 0, 2)]
    assert read_plan(12, 3, 2, 1) == [(1, 2, 4), (2, 0, 4)]


def test_more_gpus_than_numbers():
    assert [read_plan(2, 4, 3, r) for r in range(3)] == [[(0, 0, 1)], [(1, 0, 1)], []]
    assert [read_plan(2, 1, 4, r) for r in range(4)] == [
        [(0, 0, 1)],
        [(0, 1, 2)],
        [],
        [],
    ]


def test_all_plans_together_read_every_number_once():
    for total in (0, 1, 7, 24, 31):
        for old in range(1, 8):
            files = np.array_split(np.arange(total), old)
            for new in range(1, 8):
                plans = [read_plan(total, old, new, r) for r in range(new)]
                read = [
                    int(i)
                    for plan in plans
                    for source, a, b in plan
                    for i in files[source][a:b]
                ]
                assert read == list(range(total)), (total, old, new)
                assert all(
                    0 <= a < b <= len(files[source])
                    for plan in plans
                    for source, a, b in plan
                )


def test_the_new_shards_are_those_of_a_fresh_cut():
    x = np.random.default_rng(0).normal(size=29)
    for old in (1, 4, 6, 40):
        for new in (1, 3, 5, 33):
            got = [load_shard(np.array_split(x, old), new, r) for r in range(new)]
            assert all(
                np.array_equal(g, w)
                for g, w in zip(got, np.array_split(x, new), strict=True)
            )


def test_an_empty_shard_has_the_type_of_the_files():
    files = [np.array([1.5], dtype=np.float32), np.array([2.5], dtype=np.float32)]
    empty = load_shard(files, 3, 2)
    assert empty.shape == (0,) and empty.dtype == np.float32


def test_the_files_are_left_alone():
    files = [np.arange(4), np.arange(4, 8)]
    load_shard(files, 2, 0)[:] = -1
    assert files[0].tolist() == [0, 1, 2, 3] and files[1].tolist() == [4, 5, 6, 7]
