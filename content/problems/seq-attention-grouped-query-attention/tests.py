import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
repeat_kv_heads, grouped_query_attention = (
    _module.repeat_kv_heads,
    _module.grouped_query_attention,
)
attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention
per_head = load_solution("seq-attention-mha-split-heads").multi_head_attention_per_head


def _random(kv_heads, seed=0):
    """Two texts with 3 queries and 5 keys.

    There are 6 query heads, and every head has 4 numbers.
    """
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(2, 3, 24)),
        rng.normal(size=(2, 5, kv_heads * 4)),
        rng.normal(size=(2, 5, kv_heads * 4)),
    )


def test_the_copies_stand_side_by_side():
    x = np.array([1.0, 2.0, 3.0]).reshape(1, 3, 1, 1)
    assert np.array_equal(repeat_kv_heads(x, 2).ravel(), [1, 1, 2, 2, 3, 3])


def test_copies_of_whole_heads():
    x = np.random.default_rng(0).normal(size=(2, 3, 5, 4))
    got = repeat_kv_heads(x, 2)
    assert got.shape == (2, 6, 5, 4)
    for h in range(6):
        assert np.array_equal(got[:, h], x[:, h // 2])
    assert np.array_equal(repeat_kv_heads(x, 1), x)


def test_every_query_head_uses_the_keys_of_its_group():
    q, k, v = _random(kv_heads=2)
    output, weights = grouped_query_attention(q, k, v, 6, 2)
    assert output.shape == (2, 6, 3, 4)
    assert weights.shape == (2, 6, 3, 5)
    for h in range(6):
        mine, shared = slice(4 * h, 4 * h + 4), slice(4 * (h // 3), 4 * (h // 3) + 4)
        want = attention(q[..., mine], k[..., shared], v[..., shared])
        assert np.allclose(output[:, h], want[0])
        assert np.allclose(weights[:, h], want[1])


def test_with_as_many_shared_heads_it_is_multi_head_attention():
    q, k, v = _random(kv_heads=6, seed=1)
    got, want = grouped_query_attention(q, k, v, 6, 6), per_head(q, k, v, 6)
    assert np.allclose(got[0], want[0])
    assert np.allclose(got[1], want[1])


def test_with_one_shared_head_all_queries_use_it():
    q, k, v = _random(kv_heads=1, seed=2)
    output, _ = grouped_query_attention(q, k, v, 6, 1)
    for h in range(6):
        assert np.allclose(output[:, h], attention(q[..., 4 * h : 4 * h + 4], k, v)[0])


def test_the_mask_counts_for_every_query_head():
    q, k, v = _random(kv_heads=3, seed=3)
    mask = np.zeros((3, 5))
    mask[:, 0] = -np.inf
    _, weights = grouped_query_attention(q, k, v, 6, 3, mask=mask)
    assert np.all(weights[..., 0] == 0)
    assert np.allclose(weights.sum(axis=-1), 1)


def test_uneven_groups_are_refused():
    rng = np.random.default_rng(0)
    q, k = rng.normal(size=(1, 2, 24)), rng.normal(size=(1, 2, 16))
    with pytest.raises(ValueError):
        grouped_query_attention(q, k, k, 6, 4)


def test_the_arrays_stay_as_they_were():
    arrays = _random(kv_heads=2, seed=4)
    before = [a.copy() for a in arrays]
    grouped_query_attention(*arrays, 6, 2)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
