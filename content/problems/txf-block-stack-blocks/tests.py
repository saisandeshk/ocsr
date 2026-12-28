import numpy as np

from _load import load_solution

_module = load_solution(__file__)
init_blocks, stack_transformer_blocks = (
    _module.init_blocks,
    _module.stack_transformer_blocks,
)
transformer_block_forward = load_solution(
    "txf-block-assemble-full-block"
).transformer_block_forward


def _case(num_layers=3, seed=0):
    """Large weights, so that every block changes the vectors visibly."""
    rng = np.random.default_rng(seed)
    return rng.normal(size=(2, 5, 8)), init_blocks(rng, num_layers, 8, 16, std=1.0)


def test_no_blocks_change_nothing():
    x, _ = _case()
    assert np.array_equal(stack_transformer_blocks(x, 2, []), x)


def test_the_result_of_one_block_goes_into_the_next():
    x, blocks = _case()
    want = x
    for params in blocks:
        want = transformer_block_forward(want, 2, **params)
    got = stack_transformer_blocks(x, 2, blocks)
    assert got.shape == (2, 5, 8)
    assert np.allclose(got, want)


def test_the_order_of_the_blocks_matters():
    x, blocks = _case(num_layers=2, seed=1)
    want = transformer_block_forward(
        transformer_block_forward(x, 2, **blocks[0]), 2, **blocks[1]
    )
    assert np.allclose(stack_transformer_blocks(x, 2, blocks), want)
    assert not np.allclose(stack_transformer_blocks(x, 2, blocks[::-1]), want)


def test_every_block_gets_the_mask():
    # If only one block had none, a change at the end would reach the front.
    x, blocks = _case(seed=2)
    mask = np.triu(np.full((5, 5), -np.inf), k=1)
    before = stack_transformer_blocks(x, 2, blocks, mask=mask)
    x[:, 4] = np.random.default_rng(20).normal(size=(2, 8))
    after = stack_transformer_blocks(x, 2, blocks, mask=mask)
    assert np.allclose(after[:, :4], before[:, :4])
    assert not np.allclose(after[:, 4], before[:, 4])


def test_every_block_gets_epsilon():
    x, blocks = _case(seed=3)
    want = x
    for params in blocks:
        want = transformer_block_forward(want, 2, eps=0.5, **params)
    assert np.allclose(stack_transformer_blocks(x, 2, blocks, eps=0.5), want)


def test_each_block_has_all_weights_in_their_shapes():
    blocks = init_blocks(np.random.default_rng(0), 3, 8, 20)
    want = dict(
        weight_o=(8, 8),
        bias_o=(8,),
        ffn_weight1=(20, 8),
        ffn_bias1=(20,),
        ffn_weight2=(8, 20),
        ffn_bias2=(8,),
    )
    want |= dict(gamma1=(8,), beta1=(8,), gamma2=(8,), beta2=(8,))
    assert len(blocks) == 3
    for params in blocks:
        assert {name: a.shape for name, a in params.items()} == want


def test_norms_and_biases_start_neutral():
    for params in init_blocks(np.random.default_rng(0), 2, 8, 16):
        assert all(np.all(params[name] == 1) for name in ("gamma1", "gamma2"))
        assert all(
            np.all(params[name] == 0)
            for name in ("beta1", "beta2", "bias_o", "ffn_bias1", "ffn_bias2")
        )


def test_what_is_added_to_the_line_starts_smaller():
    # 2 * 8 = 16 additions, so a quarter.
    # 128 * 128 numbers give the spread to about half a percent.
    for params in init_blocks(np.random.default_rng(1), 8, 128, 512, std=0.1):
        assert np.isclose(params["ffn_weight1"].std(), 0.1, rtol=0.03)
        assert np.isclose(params["ffn_weight2"].std(), 0.025, rtol=0.03)
        assert np.isclose(params["weight_o"].std(), 0.025, rtol=0.03)
        assert abs(params["ffn_weight1"].mean()) < 0.002


def test_what_a_deep_stack_adds_does_not_grow():
    # Attention would tie the words together, so there is one word only.
    added = []
    for num_layers in (2, 32):
        rng = np.random.default_rng(2)
        x = rng.normal(size=(50, 1, 32))
        added.append(
            (
                stack_transformer_blocks(
                    x, 4, init_blocks(rng, num_layers, 32, 64, std=0.1)
                )
                - x
            ).std()
        )
    assert 0.6 < added[1] / added[0] < 1.6


def test_no_two_blocks_share_an_array():
    blocks = init_blocks(np.random.default_rng(3), 3, 4, 8)
    arrays = [a for params in blocks for a in params.values()]
    assert len({id(a) for a in arrays}) == 30
    assert not np.array_equal(blocks[0]["weight_o"], blocks[1]["weight_o"])


def test_the_same_seed_gives_the_same_start():
    one, two = (init_blocks(np.random.default_rng(4), 2, 4, 8) for _ in range(2))
    assert all(np.array_equal(a[name], b[name]) for a, b in zip(one, two) for name in a)


def test_the_vectors_stay_as_they_were():
    x, blocks = _case(seed=5)
    before = x.copy()
    stack_transformer_blocks(x, 2, blocks)
    assert np.array_equal(x, before)
