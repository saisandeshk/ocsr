import numpy as np

from _load import load_solution

transformer_block_forward = load_solution(__file__).transformer_block_forward
layer_norm = load_solution("txf-block-layer-norm-forward").layer_norm_forward
feedforward = load_solution("txf-block-feedforward-sublayer").feedforward_sublayer
attention = load_solution(
    "seq-attention-mha-concat-output-projection"
).multi_head_attention


def _case(seed=0, B=2, T=5, d=8, h=12):
    """Vectors, and weights that are different in every place."""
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
    return rng.normal(size=(B, T, d)), {
        name: rng.normal(size=shape) for name, shape in shapes.items()
    }


def _silent(weights, *names):
    """The same weights with these set to 0."""
    return weights | {name: np.zeros_like(weights[name]) for name in names}


def test_a_block_that_adds_nothing_is_the_identity():
    x, weights = _case()
    weights = _silent(weights, "weight_o", "bias_o", "ffn_weight2", "ffn_bias2")
    assert np.array_equal(transformer_block_forward(x, 2, **weights), x)


def test_attention_reads_the_normalized_words():
    x, weights = _case(seed=1)
    normed = layer_norm(x, weights["gamma1"], weights["beta1"])
    want = (
        x
        + attention(normed, normed, normed, 2, weights["weight_o"], weights["bias_o"])[
            0
        ]
    )
    got = transformer_block_forward(
        x, 2, **_silent(weights, "ffn_weight2", "ffn_bias2")
    )
    assert np.allclose(got, want)


def test_the_second_branch_alone():
    x, weights = _case(seed=2)
    normed = layer_norm(x, weights["gamma2"], weights["beta2"])
    want = x + feedforward(
        normed,
        *(weights[f"ffn_{name}"] for name in ("weight1", "bias1", "weight2", "bias2")),
    )
    got = transformer_block_forward(x, 2, **_silent(weights, "weight_o", "bias_o"))
    assert np.allclose(got, want)


def test_the_second_branch_starts_after_the_first_addition():
    # Attention adds only its bias here, so the block is its second half,
    # applied to x + bias.
    x, weights = _case(seed=3)
    weights = _silent(weights, "weight_o")
    want = transformer_block_forward(
        x + weights["bias_o"], 2, **_silent(weights, "bias_o")
    )
    assert np.allclose(transformer_block_forward(x, 2, **weights), want)


def test_both_halves_one_after_the_other():
    x, weights = _case(seed=4)
    first = transformer_block_forward(
        x, 4, **_silent(weights, "ffn_weight2", "ffn_bias2")
    )
    both = transformer_block_forward(first, 4, **_silent(weights, "weight_o", "bias_o"))
    assert np.allclose(transformer_block_forward(x, 4, **weights), both)


def test_with_a_causal_mask_no_word_sees_a_later_one():
    x, weights = _case(seed=5)
    mask = np.triu(np.full((5, 5), -np.inf), k=1)
    before = transformer_block_forward(x, 2, mask=mask, **weights)
    x[:, 3:] = np.random.default_rng(50).normal(size=(2, 2, 8))
    after = transformer_block_forward(x, 2, mask=mask, **weights)
    assert np.allclose(after[:, :3], before[:, :3])
    assert not np.allclose(after[:, 3:], before[:, 3:])


def test_epsilon_reaches_both_norms():
    # With a huge epsilon, a normalized vector is almost beta.
    # So the branches add the same to any words.
    x, weights = _case(seed=6)
    other = np.random.default_rng(60).normal(size=x.shape)
    for silent in (("ffn_weight2", "ffn_bias2"), ("weight_o", "bias_o")):
        quiet = _silent(weights, *silent)
        added = [
            transformer_block_forward(a, 2, eps=1e12, **quiet) - a for a in (x, other)
        ]
        assert np.allclose(added[0], added[1], atol=1e-4)


def test_the_words_stay_as_they_were():
    x, weights = _case(seed=7)
    before = x.copy()
    transformer_block_forward(x, 2, **weights)
    assert np.array_equal(x, before)
