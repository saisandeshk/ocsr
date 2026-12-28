import numpy as np


def new_cache(B: int, longest: int, d: int) -> dict:
    """An empty cache: "keys" and "values", zeros of the shape (B, longest, d),
    and "length", 0."""
    return {
        "keys": np.zeros((B, longest, d)),
        "values": np.zeros((B, longest, d)),
        "length": 0,
    }


def step(
    x: np.ndarray,
    cache: dict,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    W_O: np.ndarray,
) -> np.ndarray:
    """What the new word (B, D) of each conversation gets from all words so far, (B, D).

    The cache grows by one.
    """
    t, (B, longest, d) = cache["length"], cache["keys"].shape
    if t == longest:
        raise ValueError(f"the cache is full: {longest} words")
    cache["keys"][:, t], cache["values"][:, t] = x @ W_K, x @ W_V
    cache["length"] = t + 1

    q = (x @ W_Q).reshape(B, -1, d)
    keys, values = cache["keys"][:, : t + 1], cache["values"][:, : t + 1]
    scores = q @ keys.swapaxes(1, 2) / np.sqrt(d)
    weights = np.exp(scores - scores.max(axis=-1, keepdims=True))
    weights /= weights.sum(axis=-1, keepdims=True)
    return (weights @ values).reshape(B, -1) @ W_O
