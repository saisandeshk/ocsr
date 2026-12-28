import ast
import inspect

import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
split_heads, multi_head_attention_per_head = (
    _module.split_heads,
    _module.multi_head_attention_per_head,
)
attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def _random(seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(2, 3, 12)),
        rng.normal(size=(2, 5, 12)),
        rng.normal(size=(2, 5, 12)),
    )


def test_one_position_is_cut_into_neighbors():
    x = np.arange(6.0).reshape(1, 1, 6)
    assert np.array_equal(split_heads(x, 3), [[[[0, 1]], [[2, 3]], [[4, 5]]]])


def test_each_head_gets_its_part_of_every_position():
    x = np.random.default_rng(0).normal(size=(2, 5, 12))
    heads = split_heads(x, 3)
    assert heads.shape == (2, 3, 5, 4)
    for h in range(3):
        assert np.array_equal(heads[:, h], x[:, :, 4 * h : 4 * h + 4])


def test_a_single_head_gets_everything():
    x = np.random.default_rng(1).normal(size=(2, 4, 6))
    assert np.array_equal(split_heads(x, 1), x[:, None])


def test_as_many_heads_as_numbers():
    x = np.random.default_rng(2).normal(size=(2, 4, 6))
    assert np.array_equal(split_heads(x, 6)[..., 0], x.transpose(0, 2, 1))


def test_a_length_that_cannot_be_cut_is_refused():
    with pytest.raises(ValueError):
        split_heads(np.zeros((1, 2, 10)), 4)


def test_each_head_attends_on_its_own():
    q, k, v = _random()
    output, weights = multi_head_attention_per_head(q, k, v, 3)
    assert output.shape == (2, 3, 3, 4)
    assert weights.shape == (2, 3, 3, 5)
    for h in range(3):
        part = slice(4 * h, 4 * h + 4)
        alone = attention(q[..., part], k[..., part], v[..., part])
        assert np.allclose(output[:, h], alone[0])
        assert np.allclose(weights[:, h], alone[1])


def test_a_mask_counts_for_every_head():
    q, k, v = _random(seed=1)
    mask = np.zeros((3, 5))
    mask[:, 2] = -np.inf
    _, weights = multi_head_attention_per_head(q, k, v, 4, mask=mask)
    assert np.all(weights[:, :, :, 2] == 0)
    assert np.allclose(weights.sum(axis=-1), 1)


def test_a_mask_can_differ_between_texts():
    q, k, v = _random(seed=2)
    mask = np.zeros((2, 1, 1, 5))
    mask[1, :, :, 3:] = -np.inf  # only the second text ends after three positions
    _, weights = multi_head_attention_per_head(q, k, v, 2, mask=mask)
    assert np.all(weights[0] > 0)
    assert np.all(weights[1, :, :, 3:] == 0)


def test_there_is_no_loop_over_the_heads():
    tree = ast.parse(inspect.getsource(split_heads))
    assert not any(
        isinstance(n, (ast.For, ast.While, ast.ListComp)) for n in ast.walk(tree)
    ), "cut all at once"


def test_the_array_stays_as_it_was():
    x = np.arange(24.0).reshape(2, 3, 4)
    split_heads(x, 2)[:] = 0
    assert x.shape == (2, 3, 4)
