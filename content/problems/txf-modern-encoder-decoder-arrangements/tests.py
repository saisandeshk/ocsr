import numpy as np

from _load import load_solution

_module = load_solution(__file__)
prefix_mask, prefix_block_forward = _module.prefix_mask, _module.prefix_block_forward
encoder_block_forward, decoder_block_forward = (
    _module.encoder_block_forward,
    _module.decoder_block_forward,
)


def _case(seed=0, T=6, d=8, h=12):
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


def _who_hears(block, x):
    """A table: does the output at position i change when the vector
    at position j does?"""
    T, before = x.shape[1], block(x)
    heard = np.zeros((T, T), dtype=bool)
    for j in range(T):
        changed = x.copy()
        changed[:, j] = np.random.default_rng(j).normal(size=changed[:, j].shape)
        heard[:, j] = ~np.isclose(block(changed), before, rtol=0, atol=1e-10).all(
            axis=(0, 2)
        )
    return heard


def test_the_mask_of_the_drawing():
    no = -np.inf
    want = [
        [0, 0, no, no, no],
        [0, 0, no, no, no],
        [0, 0, 0, no, no],
        [0, 0, 0, 0, no],
        [0, 0, 0, 0, 0],
    ]
    assert np.array_equal(prefix_mask(5, 2), want)


def test_both_ends_of_the_scale():
    causal = np.where(np.arange(4) <= np.arange(4)[:, None], 0, -np.inf)
    assert np.array_equal(prefix_mask(4, 0), causal)
    assert np.array_equal(prefix_mask(4, 1), causal)
    assert np.array_equal(prefix_mask(4, 4), np.zeros((4, 4)))


def test_in_an_encoder_everybody_hears_everybody():
    x, weights = _case()
    heard = _who_hears(lambda x: encoder_block_forward(x, 2, **weights), x)
    assert heard.all()


def test_in_a_decoder_nobody_hears_the_future():
    x, weights = _case(seed=1)
    heard = _who_hears(lambda x: decoder_block_forward(x, 2, **weights), x)
    assert np.array_equal(heard, np.tril(np.ones((6, 6), dtype=bool)))


def test_with_a_prefix_the_first_part_reads_and_the_rest_writes():
    x, weights = _case(seed=2)
    heard = _who_hears(lambda x: prefix_block_forward(x, 2, 3, **weights), x)
    assert np.array_equal(heard, np.isfinite(prefix_mask(6, 3)))


def test_the_prefix_can_be_computed_ahead():
    # What is written later changes nothing about the part that was read.
    x, weights = _case(seed=3)
    whole = prefix_block_forward(x, 2, 4, **weights)
    assert np.allclose(whole[:, :4], encoder_block_forward(x[:, :4], 2, **weights))


def test_every_head_and_weight_reaches_the_block():
    x, weights = _case(seed=5)
    block = load_solution("txf-block-assemble-full-block").transformer_block_forward
    assert np.allclose(encoder_block_forward(x, 4, **weights), block(x, 4, **weights))
    assert np.allclose(
        decoder_block_forward(x, 4, **weights),
        block(x, 4, mask=prefix_mask(6, 0), **weights),
    )


def test_the_shape_and_the_words_stay():
    x, weights = _case(seed=4)
    before = x.copy()
    for block in (encoder_block_forward, decoder_block_forward):
        assert block(x, 4, **weights).shape == (2, 6, 8)
    assert np.array_equal(x, before)
