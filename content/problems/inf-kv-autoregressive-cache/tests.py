import numpy as np
import pytest

from _load import load_solution

_module = load_solution(__file__)
KVCache, autoregressive_decode_with_cache = (
    _module.KVCache,
    _module.autoregressive_decode_with_cache,
)


def _setting(T, seed=0, d=5, d_k=4, d_v=3):
    rng = np.random.default_rng(seed)
    return (
        rng.normal(size=(T, d)),
        rng.normal(size=(d, d_k)),
        rng.normal(size=(d, d_k)),
        rng.normal(size=(d, d_v)),
    )


def _last_word_from_scratch(X, W_Q, W_K, W_V):
    scores = X @ W_K @ (X[-1] @ W_Q) / np.sqrt(W_K.shape[1])
    e = np.exp(scores - scores.max())
    return e / e.sum() @ (X @ W_V)


def test_the_cache_holds_what_was_stored():
    cache = KVCache(4, 2, 1)
    assert len(cache) == 0
    K, V = cache.append(np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[5.0], [6.0]]))
    assert (
        len(cache) == 2 and K.tolist() == [[1, 2], [3, 4]] and V.tolist() == [[5], [6]]
    )
    K, V = cache.append(np.array([[7.0, 8.0]]), np.array([[9.0]]))
    assert (
        len(cache) == 3
        and K.tolist() == [[1, 2], [3, 4], [7, 8]]
        and V.tolist() == [[5], [6], [9]]
    )


def test_the_memory_is_reserved_once():
    cache = KVCache(10, 3, 3)
    first, _ = cache.append(np.ones((2, 3)), np.ones((2, 3)))
    later, _ = cache.append(np.zeros((1, 3)), np.zeros((1, 3)))
    assert np.shares_memory(first, later)


def test_the_cache_keeps_its_own_copy_of_new_rows():
    cache, k, v = KVCache(4, 2, 2), np.ones((1, 2)), np.ones((1, 2))
    cache.append(k, v)
    k[:] = v[:] = 99
    K, V = cache.append(np.zeros((1, 2)), np.zeros((1, 2)))
    assert K.tolist() == V.tolist() == [[1, 1], [0, 0]]


def test_a_full_cache_refuses_more():
    cache = KVCache(3, 1, 1)
    cache.append(np.ones((2, 1)), np.ones((2, 1)))
    with pytest.raises(ValueError):
        cache.append(np.zeros((2, 1)), np.zeros((2, 1)))
    assert len(cache) == 2
    K, _ = cache.append(np.full((1, 1), 5.0), np.ones((1, 1)))
    assert K.tolist() == [[1], [1], [5]]
    # One row fits by broadcasting into the 0 rows that are left,
    # and NumPy says nothing.
    with pytest.raises(ValueError):
        cache.append(np.ones((1, 1)), np.ones((1, 1)))


def test_a_run_by_hand():
    # Equal scores for all words, so each output is the mean of the values so far.
    X = np.array([[1.0, 0.0], [0.0, 1.0]])
    got = autoregressive_decode_with_cache(
        X, np.zeros((2, 2)), np.eye(2), np.eye(2), [np.array([4.0, 2.0])]
    )
    assert np.allclose(got["prefill_output"], [[1, 0], [0.5, 0.5]])
    assert np.allclose(got["generated_outputs"], [[5 / 3, 1]])
    assert got["final_cache_len"] == 3


def test_no_word_of_the_prompt_sees_a_later_one():
    X, *W = _setting(6)
    got = autoregressive_decode_with_cache(X, *W, [])["prefill_output"]
    assert got.shape == (6, 3)
    for t in range(6):
        assert np.allclose(got[t], _last_word_from_scratch(X[: t + 1], *W))


def test_each_new_word_gets_what_the_whole_text_would_give():
    X, *W = _setting(9, seed=1)
    got = autoregressive_decode_with_cache(X[:4], *W, list(X[4:]))
    assert got["generated_outputs"].shape == (5, 3) and got["final_cache_len"] == 9
    for i in range(5):
        assert np.allclose(
            got["generated_outputs"][i], _last_word_from_scratch(X[: 5 + i], *W)
        )


def test_the_split_between_prompt_and_new_words_does_not_matter():
    X, *W = _setting(7, seed=2)
    want = autoregressive_decode_with_cache(X, *W, [])["prefill_output"]
    for T in (1, 3, 6):
        got = autoregressive_decode_with_cache(X[:T], *W, list(X[T:]))
        assert np.allclose(
            np.vstack([got["prefill_output"], got["generated_outputs"]]), want
        )


def test_without_new_words():
    X, *W = _setting(2)
    got = autoregressive_decode_with_cache(X, *W, [])
    assert got["generated_outputs"].shape == (0, 3) and got["final_cache_len"] == 2


def test_the_arguments_stay_as_they_were():
    X, *W = _setting(5, seed=3)
    keep = X.copy()
    autoregressive_decode_with_cache(X[:3], *W, [X[3], X[4]])
    assert np.array_equal(X, keep)
