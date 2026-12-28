import ast
from pathlib import Path

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
unpack_qkv, multi_head_attention = _module.unpack_qkv, _module.multi_head_attention


def _random(T=5, d=12, seed=0):
    rng = np.random.default_rng(seed)
    return [rng.normal(size=(T, d)), *rng.normal(size=(4, d, d))]


def _head_by_head(X, W_Q, W_K, W_V, W_O, n_heads, mask):
    """The definition, one head and one word after the other."""
    T, d = X.shape
    w, out = d // n_heads, np.zeros((T, d))
    for h in range(n_heads):
        part = slice(h * w, (h + 1) * w)
        q, k, v = X @ W_Q[:, part], X @ W_K[:, part], X @ W_V[:, part]
        for i in range(T):
            e = np.exp(k @ q[i] / np.sqrt(w)) * mask[i]
            out[i, part] = e @ v / e.sum()
    return out @ W_O


def test_the_packed_matrix_holds_three_side_by_side():
    W_Q, W_K, W_V = unpack_qkv(np.array([[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]]))
    assert np.array_equal(W_Q, [[1, 2], [7, 8]])
    assert np.array_equal(W_K, [[3, 4], [9, 10]])
    assert np.array_equal(W_V, [[5, 6], [11, 12]])


def test_a_single_word_only_goes_through_the_values():
    # One word gives itself all the weight, so the result is x W_V W_O.
    X, W_Q, W_K, W_V, W_O = _random(T=1)
    assert np.allclose(multi_head_attention(X, W_Q, W_K, W_V, W_O, 3), X @ W_V @ W_O)


def test_head_by_head_gives_the_same():
    arrays = _random(seed=1)
    for n_heads in (1, 3, 4, 12):
        got = multi_head_attention(*arrays, n_heads)
        assert got.shape == (5, 12)
        assert np.allclose(got, _head_by_head(*arrays, n_heads, np.ones((5, 5))))


def test_the_mask_holds_for_every_head():
    arrays, mask = _random(seed=2), np.tril(np.ones((5, 5)))
    assert np.allclose(
        multi_head_attention(*arrays, 4, mask), _head_by_head(*arrays, 4, mask)
    )


def test_each_matrix_does_its_own_job():
    # Without queries every word is weighted alike,
    # and the result is the mean of the values.
    X, _, W_K, W_V, W_O = _random(seed=3)
    zero = np.zeros((12, 12))
    mean = np.broadcast_to((X @ W_V @ W_O).mean(axis=0), (5, 12))
    assert np.allclose(multi_head_attention(X, zero, W_K, W_V, W_O, 3), mean)
    assert np.allclose(multi_head_attention(X, W_K, zero, W_V, W_O, 3), mean)
    assert np.allclose(multi_head_attention(X, W_K, W_K, zero, W_O, 3), 0)


def test_there_is_no_loop_over_the_heads():
    tree = ast.parse(Path(_module.__file__).read_text())
    assert not any(
        isinstance(node, (ast.For, ast.While, ast.comprehension))
        for node in ast.walk(tree)
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=4)
    before = [a.copy() for a in arrays]
    multi_head_attention(*arrays, 3)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
