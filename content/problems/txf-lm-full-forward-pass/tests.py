import numpy as np

from _load import load_solution

_module = load_solution(__file__)
full_lm_forward, sees_the_future = _module.full_lm_forward, _module.sees_the_future
_blocks = load_solution("txf-block-stack-blocks")
encoding = load_solution(
    "research-sinusoidal-positional-encoding"
).sinusoidal_positional_encoding


def _model(V=11, d=8, layers=2, seed=0):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(V, d)),
        _blocks.init_blocks(rng, layers, d, 16, std=0.3),
        rng.normal(size=(V, d)),
    )


def _causal(T, shift=1):
    return np.where(np.arange(T) >= np.arange(T)[:, None] + shift, -np.inf, 0.0)


def test_without_blocks_by_hand():
    # d = 2: position 0 adds [0, 1], position 1 adds [sin 1, cos 1].
    E = np.array([[1.0, 0.0], [0.0, 2.0], [1.0, 1.0]])
    got = full_lm_forward(np.array([[1, 0]]), E, [], 1, tied=True)
    x = np.array([[0.0, 3.0], [1 + np.sin(1), np.cos(1)]])
    assert got.shape == (1, 2, 3) and np.allclose(
        got[0], [[v @ row for row in E] for v in x]
    )


def test_blocks_and_an_output_table_of_its_own():
    E, blocks, W = _model()
    ids, mask = np.array([[3, 1, 4, 1, 5], [9, 2, 6, 5, 3]]), _causal(5)
    x = E[ids] + encoding(5, 8)
    want = _blocks.stack_transformer_blocks(x, 2, blocks, mask=mask) @ W.T
    assert np.allclose(full_lm_forward(ids, E, blocks, 2, False, W, mask), want)


def test_a_shared_table_is_used_at_the_end():
    E, blocks, W = _model(seed=1)
    ids = np.array([[3, 1, 4]])
    want = _blocks.stack_transformer_blocks(E[ids] + encoding(3, 8), 4, blocks) @ E.T
    assert np.allclose(full_lm_forward(ids, E, blocks, 4, True, W), want)


def test_the_same_word_differs_by_its_position():
    E, blocks, _ = _model(seed=2)
    got = full_lm_forward(np.array([[7, 7, 7]]), E, blocks, 2, True)[0]
    assert not np.allclose(got[0], got[1]) and not np.allclose(got[1], got[2])


def test_texts_of_a_batch_do_not_mix():
    E, blocks, _ = _model(seed=3)
    ids = np.array([[1, 2, 3, 4], [5, 6, 7, 8]])
    both = full_lm_forward(ids, E, blocks, 2, True, mask=_causal(4))
    assert np.allclose(
        both[1:], full_lm_forward(ids[1:], E, blocks, 2, True, mask=_causal(4))
    )


def test_a_causal_model_does_not_peek():
    E, blocks, _ = _model(seed=4)
    ids = np.array([[3, 1, 4, 10], [2, 7, 10, 0]])
    assert (
        sees_the_future(
            lambda t: full_lm_forward(t, E, blocks, 2, True, mask=_causal(4)), ids, 11
        )
        is False
    )


def test_missing_and_shifted_masks_are_found():
    E, blocks, _ = _model(seed=5)
    ids = np.array([[3, 1, 4, 1, 5]])
    for mask in (None, _causal(5, shift=2)):
        assert (
            sees_the_future(
                lambda t: full_lm_forward(t, E, blocks, 2, True, mask=mask), ids, 11
            )
            is True
        )


def test_a_leak_at_a_single_place_is_found():
    # Position 1 looks at word 2, and nothing else is wrong.
    def forward(ids):
        out = np.cumsum(np.eye(6)[ids], axis=1)
        out[:, 1] += np.eye(6)[ids[:, 2]]
        return out

    assert sees_the_future(forward, np.array([[5, 5, 5, 5]]), 6) is True


def test_a_look_at_the_last_word_is_found():
    def forward(ids):
        out = np.cumsum(np.eye(6)[ids], axis=1)
        out[:, 0] += np.eye(6)[ids[:, -1]]
        return out

    assert sees_the_future(forward, np.array([[1, 2, 3]]), 6) is True
    assert sees_the_future(forward, np.array([[1, 2]]), 6) is True


def test_only_valid_words_are_asked_and_rounding_is_forgiven():
    seen = []

    def forward(ids):
        assert ids.min() >= 0 and ids.max() < 3
        seen.append(ids.copy())
        return np.cumsum(np.eye(3)[ids], axis=1) + 1e-12 * len(seen)

    ids = np.array([[2, 2, 0], [1, 2, 2]])
    assert sees_the_future(forward, ids, 3) is False
    assert ids.tolist() == [[2, 2, 0], [1, 2, 2]]
    assert all(np.all((other != ids).sum(axis=1) == 1) for other in seen[1:])
