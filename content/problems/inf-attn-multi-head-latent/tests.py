import tracemalloc

import numpy as np

from _load import load_solution

_module = load_solution(__file__)
multi_head_latent_attention, attend_from_latents = (
    _module.multi_head_latent_attention,
    _module.attend_from_latents,
)
multi_head_attention = load_solution("inf-attn-multi-head").multi_head_attention


def _random(T=5, d=12, r=2, seed=0):
    """X, W_Q, W_DKV, W_UK, W_UV, W_O."""
    rng = np.random.default_rng(seed)
    return [
        rng.normal(size=shape)
        for shape in ((T, d), (d, d), (d, r), (r, d), (r, d), (d, d))
    ]


def test_what_is_stored():
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random()
    output, C = multi_head_latent_attention(X, W_Q, W_DKV, W_UK, W_UV, W_O, 3)
    assert output.shape == (5, 12)
    assert np.allclose(C, X @ W_DKV)


def test_it_is_ordinary_attention_with_a_matrix_in_two_parts():
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random(seed=1)
    for n_heads in (1, 3, 4):
        for mask in (None, np.tril(np.ones((5, 5)))):
            got, _ = multi_head_latent_attention(
                X, W_Q, W_DKV, W_UK, W_UV, W_O, n_heads, mask
            )
            want = multi_head_attention(
                X, W_Q, W_DKV @ W_UK, W_DKV @ W_UV, W_O, n_heads, mask
            )
            assert np.allclose(got, want)


def test_a_step_with_one_word_in_the_store():
    # The only word gets all the weight, and its values come from its latent.
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random(T=1, seed=2)
    C = X @ W_DKV
    assert np.allclose(
        attend_from_latents(X[0], C, W_Q, W_UK, W_UV, W_O, 3), (C @ W_UV @ W_O)[0]
    )


def test_writing_word_by_word_gives_the_causal_layer():
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random(T=6, r=3, seed=3)
    for n_heads in (1, 2, 4):
        want, C = multi_head_latent_attention(
            X, W_Q, W_DKV, W_UK, W_UV, W_O, n_heads, np.tril(np.ones((6, 6)))
        )
        steps = [
            attend_from_latents(X[t], C[: t + 1], W_Q, W_UK, W_UV, W_O, n_heads)
            for t in range(6)
        ]
        assert np.allclose(steps, want)


def test_a_step_never_builds_the_keys_of_all_words():
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random(T=4000, d=256, r=4, seed=4)
    C = X @ W_DKV
    keys = X.nbytes
    tracemalloc.start()
    attend_from_latents(X[-1], C, W_Q, W_UK, W_UV, W_O, 4)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < keys / 4, (
        f"{peak / keys:.0%} of the memory for the keys of all words was in use"
    )


def test_large_scores_do_not_overflow():
    X, W_Q, W_DKV, W_UK, W_UV, W_O = _random(seed=5)
    with np.errstate(over="raise", invalid="raise"):
        got = attend_from_latents(X[-1], X @ W_DKV, 1000 * W_Q, W_UK, W_UV, W_O, 3)
    want = multi_head_latent_attention(X, 1000 * W_Q, W_DKV, W_UK, W_UV, W_O, 3)[0][-1]
    assert np.allclose(got, want)


def test_the_arrays_stay_as_they_were():
    arrays = _random(seed=6)
    before = [a.copy() for a in arrays]
    X, W_Q, W_DKV, W_UK, W_UV, W_O = arrays
    _, C = multi_head_latent_attention(*arrays, 3)
    attend_from_latents(X[-1], C, W_Q, W_UK, W_UV, W_O, 3)
    assert all(np.array_equal(a, b) for a, b in zip(arrays, before))
