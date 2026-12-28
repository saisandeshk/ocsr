import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
split_heads, join_projections = _module.split_heads, _module.join_projections


def test_one_position_is_cut_into_neighbors():
    assert np.array_equal(
        split_heads(np.array([[1, 2, 3, 4, 5, 6]]), 3), [[[1, 2]], [[3, 4]], [[5, 6]]]
    )


def test_each_head_gets_its_part_of_every_position():
    x = np.random.default_rng(0).normal(size=(5, 12))
    heads = split_heads(x, 3)
    assert heads.shape == (3, 5, 4)
    for i in range(3):
        assert np.array_equal(heads[i], x[:, 4 * i : 4 * i + 4])


def test_a_single_head_gets_everything():
    x = np.random.default_rng(1).normal(size=(3, 4))
    assert np.array_equal(split_heads(x, 1), x[None])


def test_two_small_matrices_side_by_side():
    got = join_projections([np.array([[1], [2]]), np.array([[3], [4]])])
    assert np.array_equal(got, [[1, 3], [2, 4]])


def test_one_product_does_the_work_of_all_heads():
    rng = np.random.default_rng(2)
    for h in (1, 2, 3, 4):
        x, parts = (
            rng.normal(size=(5, 12)),
            [rng.normal(size=(12, 12 // h)) for _ in range(h)],
        )
        heads = split_heads(x @ join_projections(parts), h)
        for i in range(h):
            assert np.allclose(heads[i], x @ parts[i])


def test_the_large_matrix_has_as_many_numbers_as_the_small_ones():
    parts = [np.full((6, 2), i) for i in range(3)]
    W = join_projections(parts)
    assert W.shape == (6, 6)
    assert np.array_equal(W[0], [0, 0, 1, 1, 2, 2])


def test_there_is_no_loop_over_the_heads():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), "all heads at once"


def test_the_arrays_stay_as_they_were():
    x, parts = np.ones((2, 4)), [np.ones((4, 2)), np.ones((4, 2))]
    split_heads(x, 2)
    join_projections(parts)[:] = 7
    assert np.array_equal(x, np.ones((2, 4)))
    assert np.array_equal(parts[0], np.ones((4, 2)))
