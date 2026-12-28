import numpy as np

from _load import load_solution

_module = load_solution(__file__)
build_causal_mask, causal_attention = (
    _module.build_causal_mask,
    _module.causal_attention,
)


def test_three_positions_by_hand():
    no = -np.inf
    assert np.array_equal(build_causal_mask(3), [[0, no, no], [0, 0, no], [0, 0, 0]])


def test_a_single_position_may_see_itself():
    assert np.array_equal(build_causal_mask(1), [[0]])


def test_the_mask_has_no_nan():
    with np.errstate(invalid="raise"):
        mask = build_causal_mask(6)
    assert not np.isnan(mask).any()
    assert np.isinf(mask).sum() == 15  # 5 + 4 + 3 + 2 + 1


def test_equal_vectors_share_the_attention():
    _, weights = causal_attention(np.ones((3, 2)))
    assert np.allclose(weights, [[1, 0, 0], [1 / 2, 1 / 2, 0], [1 / 3, 1 / 3, 1 / 3]])


def test_the_first_position_gets_its_own_vector():
    x = np.random.default_rng(0).normal(size=(5, 3))
    output, _ = causal_attention(x)
    assert output.shape == (5, 3)
    assert np.allclose(output[0], x[0])


def test_a_later_vector_changes_nothing_before_it():
    x = np.random.default_rng(1).normal(size=(6, 4))
    before, _ = causal_attention(x)
    for t in range(1, 6):
        changed = x.copy()
        changed[t:] += 3
        after, _ = causal_attention(changed)
        assert np.allclose(after[:t], before[:t])
        assert not np.allclose(after[t], before[t])


def test_a_part_of_the_text_gives_the_same_as_the_whole():
    x = np.random.default_rng(2).normal(size=(2, 7, 4))
    whole, _ = causal_attention(x)
    part, _ = causal_attention(x[:, :3])
    assert np.allclose(whole[:, :3], part)


def test_every_row_of_weights_adds_up_to_one():
    _, weights = causal_attention(np.random.default_rng(3).normal(size=(2, 3, 5, 4)))
    assert weights.shape == (2, 3, 5, 5)
    assert np.allclose(weights.sum(axis=-1), 1)
    assert np.all(np.triu(weights, k=1) == 0)
