import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


class KVCache:
    """Keys and values of all words so far, in memory that is reserved once."""

    def __init__(self, capacity: int, d_k: int, d_v: int):
        """Reserves room for capacity words."""
        ...

    def __len__(self) -> int:
        """The number of words stored."""
        ...

    def append(self, k: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Stores k (n, d_k) and v (n, d_v).

        Returns views of all keys and all values so far.
        """
        ...


def autoregressive_decode_with_cache(
    X_prompt: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    new_tokens: list[np.ndarray],
) -> dict:
    """The prompt (T, d) at once, then one word (d,) after the other,
    each computed only once."""
    ...
