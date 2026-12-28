import numpy as np

from _load import load_solution

_module = load_solution(__file__)
concat_heads, multi_head_attention = _module.concat_heads, _module.multi_head_attention
_split = load_solution("seq-attention-mha-split-heads")
split_heads, per_head = _split.split_heads, _split.multi_head_attention_per_head


def _random(seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(2, 3, 12)),
        rng.normal(size=(2, 5, 12)),
        rng.normal(size=(2, 5, 12)),
    )


def test_two_heads_side_by_side():
    x = np.array([[[[1, 2], [3, 4], [5, 6]], [[7, 8], [9, 10], [11, 12]]]])
    assert np.array_equal(
        concat_heads(x), [[[1, 2, 7, 8], [3, 4, 9, 10], [5, 6, 11, 12]]]
    )


def test_joining_undoes_the_cut():
    x = np.random.default_rng(0).normal(size=(2, 5, 12))
    for num_heads in (1, 2, 3, 12):
        assert np.array_equal(concat_heads(split_heads(x, num_heads)), x)


def test_a_last_layer_that_changes_nothing():
    q, k, v = _random()
    output, weights = multi_head_attention(q, k, v, 3, np.eye(12), np.zeros(12))
    heads, want = per_head(q, k, v, 3)
    assert output.shape == (2, 3, 12)
    for h in range(3):
        assert np.allclose(output[:, :, 4 * h : 4 * h + 4], heads[:, h])
    assert np.allclose(weights, want)


def test_the_last_layer_mixes_the_heads():
    # The first output is number 0 of head 0 plus number 0 of head 1, and 10 more.
    # All others are 0.
    q, k, v = _random(seed=1)
    weight_o, bias_o = np.zeros((12, 12)), np.zeros(12)
    weight_o[0, 0] = weight_o[0, 6] = 1
    bias_o[0] = 10
    output, _ = multi_head_attention(q, k, v, 2, weight_o, bias_o)
    heads, _ = per_head(q, k, v, 2)
    assert np.allclose(output[:, :, 0], heads[:, 0, :, 0] + heads[:, 1, :, 0] + 10)
    assert np.allclose(output[:, :, 1:], 0)


def test_the_weights_come_back_for_every_head():
    q, k, v = _random(seed=2)
    _, weights = multi_head_attention(q, k, v, 4, np.eye(12), np.zeros(12))
    assert weights.shape == (2, 4, 3, 5)
    assert np.allclose(weights.sum(axis=-1), 1)


def test_the_mask_reaches_the_heads():
    q, k, v = _random(seed=3)
    mask = np.zeros((3, 5))
    mask[:, 3:] = -np.inf
    got = multi_head_attention(q, k, v, 3, np.eye(12), np.zeros(12), mask=mask)
    want = multi_head_attention(q, k[:, :3], v[:, :3], 3, np.eye(12), np.zeros(12))
    assert np.allclose(got[0], want[0])
    assert np.all(got[1][..., 3:] == 0)


def test_the_arrays_stay_as_they_were():
    arrays = [*_random(seed=4), np.eye(12), np.ones(12)]
    before = [a.copy() for a in arrays]
    q, k, v, weight_o, bias_o = arrays
    multi_head_attention(q, k, v, 3, weight_o, bias_o)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
