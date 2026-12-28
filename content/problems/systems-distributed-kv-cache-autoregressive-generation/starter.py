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
    ...


def first_difference(one: dict, other: dict) -> int | None:
    """The position of the first word whose outputs differ by more
    than 1e-8, or None."""
    ...


def outputs_match(
    X_prompt: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    new_tokens: list[np.ndarray],
) -> bool:
    """Whether the version with the cache and the one without it give
    the same outputs."""
    ...
