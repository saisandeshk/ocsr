import numpy as np

from _load import load_solution

autoregressive_decode_with_cache = load_solution(
    "inf-kv-autoregressive-cache"
).autoregressive_decode_with_cache


def generate_without_cache(
    X_prompt: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    new_tokens: list[np.ndarray],
) -> dict:
    """The outputs for the prompt (T, d) and for each new word (d,),
    all computed from the start each time.

    Returns "prefill_output" (T, d_v), "generated_outputs" (n, d_v)
    and "final_cache_len".
    """
    T = len(X_prompt)
    text = np.concatenate([X_prompt, np.reshape(new_tokens, (-1, X_prompt.shape[1]))])
    outputs = np.empty((len(new_tokens), W_V.shape[1]))
    for i in range(len(new_tokens)):
        outputs[i] = causal_attention(text[: T + i + 1], W_Q, W_K, W_V)[-1]
    return {
        "prefill_output": causal_attention(X_prompt, W_Q, W_K, W_V),
        "generated_outputs": outputs,
        "final_cache_len": len(text),
    }


def causal_attention(
    X: np.ndarray, W_Q: np.ndarray, W_K: np.ndarray, W_V: np.ndarray
) -> np.ndarray:
    scores = (X @ W_Q) @ (X @ W_K).T / np.sqrt(W_K.shape[1])
    scores[np.triu_indices(len(X), k=1)] = -np.inf
    weights = np.exp(scores - scores.max(axis=1, keepdims=True))
    return weights / weights.sum(axis=1, keepdims=True) @ (X @ W_V)


def first_difference(one: dict, other: dict) -> int | None:
    """The position of the first word whose outputs differ by more
    than 1e-8, or None."""
    a, b = (
        np.concatenate([run["prefill_output"], run["generated_outputs"]])
        for run in (one, other)
    )
    wrong = np.flatnonzero((np.abs(a - b) > 1e-8).any(axis=1))
    return int(wrong[0]) if len(wrong) else None


def outputs_match(
    X_prompt: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    new_tokens: list[np.ndarray],
) -> bool:
    """Whether the version with the cache and the one without it give
    the same outputs."""
    run = (X_prompt, W_Q, W_K, W_V, new_tokens)
    return (
        first_difference(
            autoregressive_decode_with_cache(*run), generate_without_cache(*run)
        )
        is None
    )
