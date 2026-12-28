import numpy as np
import solution
from solution import (
    autoregressive_decode_with_cache,
    first_difference,
    generate_without_cache,
    outputs_match,
)


def model(d=5, d_k=3, d_v=4, words=9, seed=0):
    rng = np.random.default_rng(seed)
    matrices = (
        rng.normal(size=(d, d_k)),
        rng.normal(size=(d, d_k)),
        rng.normal(size=(d, d_v)),
    )
    return rng.normal(size=(words, d)), matrices


def by_hand(X, W_Q, W_K, W_V, t):
    """The output for word t, with loops: a mean of the values up to t."""
    scores = [
        np.dot(X[t] @ W_Q, X[s] @ W_K) / np.sqrt(W_K.shape[1]) for s in range(t + 1)
    ]
    weights = np.exp(scores) / np.sum(np.exp(scores))
    return sum(w * (X[s] @ W_V) for s, w in enumerate(weights))


def test_the_prompt_is_computed_with_a_causal_mask():
    X, W = model()
    run = generate_without_cache(X[:4], *W, [])
    np.testing.assert_allclose(
        run["prefill_output"], [by_hand(X, *W, t) for t in range(4)], atol=1e-10
    )


def test_each_new_word_sees_everything_before_it():
    X, W = model(seed=1)
    run = generate_without_cache(X[:4], *W, list(X[4:]))
    np.testing.assert_allclose(
        run["generated_outputs"], [by_hand(X, *W, t) for t in range(4, 9)], atol=1e-10
    )


def test_the_result_looks_like_that_of_the_cache():
    X, W = model()
    one, other = (
        f(X[:3], *W, list(X[3:]))
        for f in (generate_without_cache, autoregressive_decode_with_cache)
    )
    assert one["prefill_output"].shape == other["prefill_output"].shape == (3, 4)
    assert one["generated_outputs"].shape == other["generated_outputs"].shape == (6, 4)
    assert one["final_cache_len"] == other["final_cache_len"] == 9


def test_no_new_words_leave_an_empty_array_of_the_right_width():
    X, W = model()
    run = generate_without_cache(X, *W, [])
    assert np.asarray(run["generated_outputs"]).shape == (0, 4)
    assert run["final_cache_len"] == 9
    assert outputs_match(X, *W, [])


def test_the_cache_agrees_with_its_twin():
    for seed in range(5):
        X, W = model(seed=seed)
        assert outputs_match(X[:1], *W, list(X[1:])) is True


def test_the_first_difference_is_counted_from_the_start_of_the_text():
    X, W = model()
    right = generate_without_cache(X[:4], *W, list(X[4:]))
    assert first_difference(right, right) is None
    for place, key, row in (
        (2, "prefill_output", 2),
        (4, "generated_outputs", 0),
        (8, "generated_outputs", 4),
    ):
        broken = right | {key: right[key].copy()}
        broken[key][row, 3] -= 1e-3
        assert first_difference(broken, right) == place


def test_rounding_is_no_difference():
    X, W = model()
    right = generate_without_cache(X[:4], *W, list(X[4:]))
    assert (
        first_difference(
            right | {"prefill_output": right["prefill_output"] + 1e-12}, right
        )
        is None
    )


def test_a_cache_that_loses_a_word_is_caught(monkeypatch):
    X, W = model()

    def forgetful(X_prompt, W_Q, W_K, W_V, new_tokens):
        run = autoregressive_decode_with_cache(X_prompt, W_Q, W_K, W_V, new_tokens)
        less = autoregressive_decode_with_cache(X_prompt[1:], W_Q, W_K, W_V, new_tokens)
        return run | {"generated_outputs": less["generated_outputs"]}

    monkeypatch.setattr(solution, "autoregressive_decode_with_cache", forgetful)
    assert outputs_match(X[:4], *W, list(X[4:])) is False


def test_the_inputs_stay_as_they_were():
    X, W = model()
    before = X.copy()
    new = list(X[4:])
    generate_without_cache(X[:4], *W, new)
    np.testing.assert_array_equal(X, before)
    assert len(new) == 5
