import numpy as np

from _load import load_solution

_module = load_solution(__file__)
compute_alibi_slopes, compute_alibi_bias = (
    _module.compute_alibi_slopes,
    _module.compute_alibi_bias,
)
alibi_causal_mask = _module.alibi_causal_mask
attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def test_the_slopes_of_eight_heads():
    want = [1 / 2, 1 / 4, 1 / 8, 1 / 16, 1 / 32, 1 / 64, 1 / 128, 1 / 256]
    assert np.allclose(compute_alibi_slopes(8), want, rtol=1e-12)


def test_other_numbers_of_heads():
    assert np.allclose(compute_alibi_slopes(1), [1 / 256])
    assert np.allclose(compute_alibi_slopes(2), [1 / 16, 1 / 256])
    # For 16 heads each slope is the one before, divided by the root of 2.
    assert np.allclose(compute_alibi_slopes(16), 2 ** (-np.arange(1, 17) / 2))
    assert np.allclose(compute_alibi_slopes(3), [2 ** (-8 / 3), 2 ** (-16 / 3), 2**-8])


def test_the_bias_by_hand():
    # Two heads that pay 1/16 and 1/256 per step.
    table = np.array([[0, 1, 2], [-1, 0, 1], [-2, -1, 0]])
    assert np.allclose(compute_alibi_bias(3, 2), [table / 16, table / 256])


def test_the_mask_keeps_the_bias_and_hides_the_future():
    mask, bias = alibi_causal_mask(5, 3), compute_alibi_bias(5, 3)
    assert mask.shape == bias.shape == (3, 5, 5)
    future = np.arange(5) > np.arange(5)[:, None]
    assert np.all(mask[:, future] == -np.inf)
    assert np.allclose(mask[:, ~future], bias[:, ~future])


def test_equal_words_are_weighted_by_distance_alone():
    x = np.ones((8, 6, 4))
    _, weights = attention(x, x, x, mask=alibi_causal_mask(6, 8))
    # From one word to the next, the weight grows by the factor e ** slope.
    for head, slope in enumerate(2.0 ** -np.arange(1, 9)):
        assert np.allclose(
            weights[head, -1, 1:] / weights[head, -1, :-1], np.exp(slope)
        )


def test_a_longer_text_continues_the_table():
    assert np.array_equal(alibi_causal_mask(9, 4)[:, :5, :5], alibi_causal_mask(5, 4))
