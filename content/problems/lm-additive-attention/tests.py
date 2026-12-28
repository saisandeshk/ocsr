import ast
import inspect

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
additive_attention = _module.additive_attention


def _random(seed=0, d_q=3, T=6, d_k=4, a=5):
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=shape) for shape in ((d_q,), (T, d_k), (d_q, a), (d_k, a), (a,))
    ]


def test_two_keys_by_hand():
    # The hidden numbers are tanh(1 - 1) = 0 and tanh(1 + 1),
    # and v makes the second score log 3.
    v = np.array([np.log(3) / np.tanh(2)])
    keys = np.array([[-1.0, 4.0], [1.0, 8.0]])
    context, weights = additive_attention(
        np.array([1.0]), keys, np.array([[1.0]]), np.array([[1.0], [0.0]]), v
    )
    assert np.allclose(weights, [0.25, 0.75])
    assert np.allclose(context, [0.5, 7])


def test_every_length_may_be_another():
    context, weights = additive_attention(*_random())
    assert context.shape == (4,)
    assert weights.shape == (6,)
    assert np.isclose(weights.sum(), 1)


def test_one_key_at_a_time():
    query, keys, W_q, W_k, v = _random(seed=1)
    context, weights = additive_attention(query, keys, W_q, W_k, v)
    e = [
        np.exp(
            sum(v[i] * np.tanh(query @ W_q[:, i] + key @ W_k[:, i]) for i in range(5))
        )
        for key in keys
    ]
    assert np.allclose(weights, np.array(e) / sum(e))
    assert np.allclose(context, sum(e[j] * keys[j] for j in range(6)) / sum(e))


def test_a_score_of_zero_for_all_gives_the_plain_mean():
    query, keys, W_q, W_k, v = _random(seed=2)
    context, weights = additive_attention(query, keys, W_q, W_k, 0 * v)
    assert np.allclose(weights, 1 / 6)
    assert np.allclose(context, keys.mean(axis=0))


def test_another_query_looks_elsewhere():
    # The query and the key are added before the tanh.
    # If they were added after it, the query would cancel out.
    query, keys, W_q, W_k, v = _random(seed=3)
    _, one = additive_attention(query, keys, W_q, W_k, v)
    _, other = additive_attention(-3 * query, keys, W_q, W_k, v)
    assert not np.allclose(one, other)


def test_large_scores_stay_finite():
    query, keys, W_q, W_k, v = _random(seed=4)
    with np.errstate(over="raise", invalid="raise"):
        context, weights = additive_attention(query, keys, W_q, W_k, 1e5 * v)
    assert np.isclose(weights.max(), 1)
    assert np.allclose(context, keys[weights.argmax()])


def test_there_is_no_loop_over_the_keys():
    tree = ast.parse(inspect.getsource(_module))
    loops = (ast.For, ast.While, ast.ListComp, ast.GeneratorExp)
    assert not any(isinstance(n, loops) for n in ast.walk(tree)), (
        "score all keys at once"
    )


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=5)
    before = [a.copy() for a in arrays]
    additive_attention(*arrays)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
