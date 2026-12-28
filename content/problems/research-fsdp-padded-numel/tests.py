import numpy as np

from _load import load_solution

_module = load_solution(__file__)
flatten_and_shard = _module.flatten_and_shard
rebuild = _module.rebuild


def some(shapes, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=s) for s in shapes]


def test_a_row_that_divides_evenly_needs_no_padding():
    got = flatten_and_shard([np.array([1, 2, 3, 4]), np.array([5, 6])], 3)
    assert got.tolist() == [[1, 2], [3, 4], [5, 6]]


def test_zeros_fill_up_the_end():
    got = flatten_and_shard([np.array([1, 2, 3]), np.array([4, 5, 6, 7])], 4)
    assert got.tolist() == [[1, 2], [3, 4], [5, 6], [7, 0]]


def test_a_matrix_is_laid_out_row_by_row():
    got = flatten_and_shard([np.array([[1, 2], [3, 4], [5, 6]])], 2)
    assert got.tolist() == [[1, 2, 3], [4, 5, 6]]
    turned = np.array(
        [[1, 3, 5], [2, 4, 6]]
    ).T  # the same matrix, but it lies in memory by columns
    assert flatten_and_shard([turned], 2).tolist() == [[1, 2, 3], [4, 5, 6]]


def test_one_gpu_gets_the_whole_row():
    assert flatten_and_shard([np.array([[1, 2]]), np.array([3])], 1).tolist() == [
        [1, 2, 3]
    ]


def test_more_gpus_than_numbers():
    assert flatten_and_shard([np.array([8, 9])], 5).tolist() == [
        [8],
        [9],
        [0],
        [0],
        [0],
    ]


def test_putting_together_from_shards_written_by_hand():
    a, b, c = rebuild(np.array([[1, 2, 3], [4, 5, 6], [7, 8, 0]]), [(2, 2), (), (3, 1)])
    assert (
        a.tolist() == [[1, 2], [3, 4]]
        and b.shape == ()
        and b == 5
        and c.tolist() == [[6], [7], [8]]
    )


def test_there_and_back_for_many_shapes():
    shapes = [(3, 4), (4,), (), (2, 3, 2), (1, 7)]
    tensors = some(shapes)
    for world in (1, 2, 3, 7, 32, 50):
        shards = flatten_and_shard(tensors, world)
        total = 12 + 4 + 1 + 12 + 7
        assert shards.shape == (world, -(-total // world))
        back = rebuild(shards, shapes)
        assert all(
            a.shape == s and np.array_equal(a, t)
            for a, s, t in zip(back, shapes, tensors, strict=True)
        )


def test_the_type_of_the_numbers_is_kept():
    assert (
        flatten_and_shard(
            [np.ones(3, dtype=np.float32), np.ones(2, dtype=np.float32)], 2
        ).dtype
        == np.float32
    )


def test_the_tensors_are_left_as_they_were():
    tensors = some([(2, 3), (5,)], seed=1)
    before = [t.copy() for t in tensors]
    flatten_and_shard(tensors, 4)[:] = 0
    assert all(np.array_equal(a, b) for a, b in zip(tensors, before))
