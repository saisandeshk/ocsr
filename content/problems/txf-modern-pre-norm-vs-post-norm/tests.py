import numpy as np

from _load import load_solution

_module = load_solution(__file__)
post_norm_transformer_block_forward = _module.post_norm_transformer_block_forward
sizes_along_the_stack = _module.sizes_along_the_stack
pre_norm_block = load_solution(
    "txf-block-assemble-full-block"
).transformer_block_forward
layer_norm = load_solution("txf-block-layer-norm-forward").layer_norm_forward
feedforward = load_solution("txf-block-feedforward-sublayer").feedforward_sublayer
attention = load_solution(
    "seq-attention-mha-concat-output-projection"
).multi_head_attention


def _case(seed=0, T=5, d=8, h=12):
    rng = np.random.default_rng(seed)
    shapes = dict(
        weight_o=(d, d),
        bias_o=d,
        ffn_weight1=(h, d),
        ffn_bias1=h,
        ffn_weight2=(d, h),
        ffn_bias2=d,
    )
    shapes |= dict(gamma1=d, beta1=d, gamma2=d, beta2=d)
    return rng.normal(size=(2, T, d)), {
        name: rng.normal(size=shape) for name, shape in shapes.items()
    }


def test_without_layers_only_the_two_norms_are_left():
    x, w = _case()
    for name in ("weight_o", "bias_o", "ffn_weight2", "ffn_bias2"):
        w[name] = np.zeros_like(w[name])
    want = layer_norm(layer_norm(x, w["gamma1"], w["beta1"]), w["gamma2"], w["beta2"])
    assert np.allclose(post_norm_transformer_block_forward(x, 2, **w), want)


def test_layer_then_add_then_norm():
    x, w = _case(seed=1)
    line = layer_norm(
        x + attention(x, x, x, 2, w["weight_o"], w["bias_o"])[0],
        w["gamma1"],
        w["beta1"],
    )
    thought = feedforward(
        line, w["ffn_weight1"], w["ffn_bias1"], w["ffn_weight2"], w["ffn_bias2"]
    )
    want = layer_norm(line + thought, w["gamma2"], w["beta2"])
    got = post_norm_transformer_block_forward(x, 2, **w)
    assert got.shape == (2, 5, 8)
    assert np.allclose(got, want)


def test_the_last_step_is_the_second_norm():
    x, w = _case(seed=2)
    w["gamma2"], w["beta2"] = np.full(8, 3.0), np.full(8, 10.0)
    got = post_norm_transformer_block_forward(x, 2, **w)
    assert np.allclose(got.mean(axis=-1), 10)
    assert np.allclose(got.std(axis=-1), 3, rtol=1e-3)


def test_with_a_causal_mask_no_word_sees_a_later_one():
    x, w = _case(seed=3)
    mask = np.triu(np.full((5, 5), -np.inf), k=1)
    before = post_norm_transformer_block_forward(x, 2, mask=mask, **w)
    x[:, 3:] = np.random.default_rng(30).normal(size=(2, 2, 8))
    after = post_norm_transformer_block_forward(x, 2, mask=mask, **w)
    assert np.allclose(after[:, :3], before[:, :3])
    assert not np.allclose(after[:, 3:], before[:, 3:])


def test_epsilon_reaches_both_norms():
    # With a huge epsilon only beta is left after a norm.
    x, w = _case(seed=4)
    assert np.allclose(
        post_norm_transformer_block_forward(x, 2, eps=1e12, **w), w["beta2"], atol=1e-4
    )
    w["ffn_weight2"], w["ffn_bias2"] = np.zeros((8, 12)), np.zeros(8)
    x_small = post_norm_transformer_block_forward(x, 2, eps=1.0, **w)
    line = layer_norm(
        x + attention(x, x, x, 2, w["weight_o"], w["bias_o"])[0],
        w["gamma1"],
        w["beta1"],
        1.0,
    )
    assert np.allclose(x_small, layer_norm(line, w["gamma2"], w["beta2"], 1.0))


def test_sizes_by_hand():
    # Every "block" doubles the vectors.
    # The root of the mean of 9 and 16 is the root of 12.5.
    double = lambda x, num_heads, factor: factor * x
    got = sizes_along_the_stack(
        double, np.array([[[3.0, 4.0]]]), 1, [dict(factor=2.0), dict(factor=5.0)]
    )
    assert np.allclose(got, np.sqrt(12.5) * np.array([1, 2, 10]))
    assert all(type(size) is float for size in got)


def test_an_empty_stack_has_one_size():
    assert sizes_along_the_stack(pre_norm_block, np.full((1, 2, 4), -3.0), 2, []) == [
        3.0
    ]


def test_the_line_grows_with_pre_norm_and_not_with_post_norm():
    blocks = [_case(seed=10 + i)[1] for i in range(12)]
    for params in blocks:
        params |= dict(
            gamma1=np.ones(8), beta1=np.zeros(8), gamma2=np.ones(8), beta2=np.zeros(8)
        )
    x = _case(seed=5)[0]
    pre = sizes_along_the_stack(pre_norm_block, x, 2, blocks)
    post = sizes_along_the_stack(post_norm_transformer_block_forward, x, 2, blocks)
    assert len(pre) == len(post) == 13
    assert pre[12] > 2.5 * pre[1]
    assert np.allclose(post[1:], 1, atol=1e-3)


def test_the_words_stay_as_they_were():
    x, w = _case(seed=6)
    before = x.copy()
    post_norm_transformer_block_forward(x, 2, **w)
    sizes_along_the_stack(pre_norm_block, x, 2, [w])
    assert np.array_equal(x, before)
