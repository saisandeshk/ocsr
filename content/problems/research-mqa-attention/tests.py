import numpy as np
import pytest
from solution import new_cache, step

rng = np.random.default_rng(0)
B, D, H, d, T = 2, 6, 3, 4, 5
W = tuple(rng.normal(size=s) for s in ((D, H * d), (D, d), (D, d), (H * d, D)))
WORDS = rng.normal(size=(T, B, D))


def whole_text(words, W_Q, W_K, W_V, W_O, t):
    """The output for word t of one conversation, with loops over heads and words."""
    out = []
    for h in range(H):
        q = words[t] @ W_Q[:, h * d : (h + 1) * d]
        scores = np.array([q @ (words[s] @ W_K) for s in range(t + 1)]) / np.sqrt(d)
        w = np.exp(scores) / np.exp(scores).sum()
        out.append(sum(w[s] * (words[s] @ W_V) for s in range(t + 1)))
    return np.concatenate(out) @ W_O


def test_an_empty_cache_has_room_and_no_words():
    cache = new_cache(2, 7, 3)
    assert cache["keys"].shape == cache["values"].shape == (2, 7, 3)
    assert cache["length"] == 0


def test_the_first_word_only_sees_itself():
    cache = new_cache(B, 4, d)
    out = step(WORDS[0], cache, *W)
    want = np.tile(WORDS[0] @ W[2], (1, H)) @ W[3]
    np.testing.assert_allclose(out, want)


def test_step_by_step_is_the_same_as_the_whole_text():
    cache = new_cache(B, T, d)
    for t in range(T):
        out = step(WORDS[t], cache, *W)
        for b in range(B):
            np.testing.assert_allclose(out[b], whole_text(WORDS[:, b], *W, t))


def test_key_and_value_go_into_the_next_free_place():
    cache = new_cache(B, 4, d)
    step(WORDS[0], cache, *W)
    step(WORDS[1], cache, *W)
    assert cache["length"] == 2
    np.testing.assert_allclose(cache["keys"][:, 1], WORDS[1] @ W[1])
    np.testing.assert_allclose(cache["values"][:, 0], WORDS[0] @ W[2])
    assert not cache["keys"][:, 2:].any()


def test_what_stands_behind_the_words_does_not_matter():
    clean, dirty = new_cache(B, 9, d), new_cache(B, 9, d)
    dirty["keys"][:], dirty["values"][:] = 50.0, np.nan
    for t in range(3):
        a, b = step(WORDS[t], clean, *W), step(WORDS[t], dirty, *W)
    np.testing.assert_allclose(a, b)


def test_a_full_cache_is_an_error_and_stays_as_it_was():
    cache = new_cache(B, 1, d)
    step(WORDS[0], cache, *W)
    before = cache["keys"].copy()
    with pytest.raises(ValueError):
        step(WORDS[1], cache, *W)
    assert cache["length"] == 1
    np.testing.assert_array_equal(cache["keys"], before)


def test_large_scores_do_not_overflow():
    cache = new_cache(B, 3, d)
    for t in range(3):
        out = step(100 * WORDS[t], cache, *W)
    assert np.isfinite(out).all()


def test_the_words_are_not_changed():
    x = WORDS[0].copy()
    step(x, new_cache(B, 2, d), *W)
    np.testing.assert_array_equal(x, WORDS[0])
