import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
group_index, pool_heads = _module.group_index, _module.pool_heads
grouped_query_attention = load_solution(
    "inf-attn-grouped-query"
).grouped_query_attention
multi_head_attention = load_solution("inf-attn-multi-head").multi_head_attention


def test_groups_of_neighbors():
    assert [group_index(h, 8, 2) for h in range(8)] == [0, 0, 0, 0, 1, 1, 1, 1]
    assert [group_index(h, 6, 3) for h in range(6)] == [0, 0, 1, 1, 2, 2]


def test_one_group_and_as_many_as_heads():
    assert [group_index(h, 5, 1) for h in range(5)] == [0, 0, 0, 0, 0]
    assert [group_index(h, 5, 5) for h in range(5)] == [0, 1, 2, 3, 4]
    assert isinstance(group_index(3, 5, 5), int)


def test_a_mean_by_hand():
    # Four heads with one column each. The groups are the columns 0, 1 and 2, 3.
    got = pool_heads(np.array([[1.0, 3, 10, 20], [0, 0, 1, 2]]), 4, 2)
    assert np.allclose(got, [[2, 15], [0, 1.5]])


def test_the_columns_of_a_head_stay_apart():
    # Two heads with three columns. The mean is taken column by column.
    got = pool_heads(np.array([[1.0, 2, 3, 5, 6, 7]]), 2, 1)
    assert np.allclose(got, [[3, 4, 5]])


def test_group_by_group():
    weight = np.random.default_rng(0).normal(size=(5, 12 * 3))
    heads = np.split(weight, 12, axis=1)
    for n_kv in (1, 2, 3, 4, 6, 12):
        want = [
            np.mean(
                [heads[h] for h in range(12) if group_index(h, 12, n_kv) == g], axis=0
            )
            for g in range(n_kv)
        ]
        assert np.allclose(pool_heads(weight, 12, n_kv), np.concatenate(want, axis=1))


def test_a_model_whose_groups_agree_does_not_change():
    rng = np.random.default_rng(1)
    X, W_Q, W_O = rng.normal(size=(4, 12)), *rng.normal(size=(2, 12, 12))
    W_K, W_V = (
        np.concatenate([a, a, a, b, b, b], axis=1)
        for a, b in rng.normal(size=(2, 2, 12, 2))
    )
    want = multi_head_attention(X, W_Q, W_K, W_V, W_O, 6)
    got = grouped_query_attention(
        X, W_Q, pool_heads(W_K, 6, 2), pool_heads(W_V, 6, 2), W_O, 6, 2
    )
    assert np.allclose(got, want)


def test_no_loop_and_no_change_of_the_weights():
    tree = ast.parse(Path(_module.__file__).read_text())
    assert not any(
        isinstance(node, (ast.For, ast.While, ast.comprehension))
        for node in ast.walk(tree)
    )
    weight = np.random.default_rng(2).normal(size=(3, 8))
    before = weight.copy()
    pool_heads(weight, 4, 2)
    assert np.array_equal(weight, before)
