import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
grouped_query_attention = _module.grouped_query_attention
multi_head_attention = load_solution("inf-attn-multi-head").multi_head_attention


def _random(n_heads, n_kv_heads, T=5, w=3, seed=0):
    rng, d = np.random.default_rng(seed), n_heads * w
    shapes = ((T, d), (d, d), (d, n_kv_heads * w), (d, n_kv_heads * w), (d, d))
    return [rng.normal(size=shape) for shape in shapes]


def _with_copies(W, n_heads, n_kv_heads):
    """The matrix for ordinary attention in which each query head has a copy
    of its shared head."""
    parts = np.split(W, n_kv_heads, axis=1)
    return np.concatenate(
        [parts[h * n_kv_heads // n_heads] for h in range(n_heads)], axis=1
    )


def test_a_single_word_shows_whose_values_each_head_gets():
    W_V = np.zeros((4, 2))
    W_V[0] = [10, 20]
    got = grouped_query_attention(np.eye(4)[:1], np.eye(4), W_V, W_V, np.eye(4), 4, 2)
    assert np.allclose(got, [[10, 10, 20, 20]])


def test_copies_would_give_the_same():
    for n_heads, n_kv_heads in ((4, 2), (6, 2), (6, 3), (8, 4)):
        X, W_Q, W_K, W_V, W_O = _random(n_heads, n_kv_heads)
        got = grouped_query_attention(X, W_Q, W_K, W_V, W_O, n_heads, n_kv_heads)
        full = [_with_copies(W, n_heads, n_kv_heads) for W in (W_K, W_V)]
        assert got.shape == X.shape
        assert np.allclose(got, multi_head_attention(X, W_Q, *full, W_O, n_heads))


def test_as_many_shared_heads_as_queries_is_ordinary_attention():
    arrays = _random(4, 4, seed=1)
    assert np.allclose(
        grouped_query_attention(*arrays, 4, 4), multi_head_attention(*arrays, 4)
    )


def test_one_shared_head_for_all():
    X, W_Q, W_K, W_V, W_O = _random(4, 1, seed=2)
    want = multi_head_attention(X, W_Q, np.tile(W_K, 4), np.tile(W_V, 4), W_O, 4)
    assert np.allclose(grouped_query_attention(X, W_Q, W_K, W_V, W_O, 4, 1), want)


def test_the_mask_holds_for_every_head():
    X, W_Q, W_K, W_V, W_O = _random(6, 2, seed=3)
    mask = np.tril(np.ones((5, 5)))
    full = [_with_copies(W, 6, 2) for W in (W_K, W_V)]
    got = grouped_query_attention(X, W_Q, W_K, W_V, W_O, 6, 2, mask)
    assert np.allclose(got, multi_head_attention(X, W_Q, *full, W_O, 6, mask))


def test_nothing_is_copied_and_nothing_is_looped():
    tree = ast.parse(Path(_module.__file__).read_text())
    names = {node.attr for node in ast.walk(tree) if isinstance(node, ast.Attribute)}
    assert not names & {"repeat", "tile", "concatenate", "stack", "hstack", "take"}, (
        "the shared heads are copied"
    )
    assert not any(
        isinstance(node, (ast.For, ast.While, ast.comprehension))
        for node in ast.walk(tree)
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(4, 2, seed=4)
    before = [a.copy() for a in arrays]
    grouped_query_attention(*arrays, 4, 2)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
