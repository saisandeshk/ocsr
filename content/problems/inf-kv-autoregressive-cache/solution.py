import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


class KVCache:
    """Keys and values of all words so far, in memory that is reserved once."""

    def __init__(self, capacity: int, d_k: int, d_v: int):
        """Reserves room for capacity words."""
        self.K, self.V, self.length = (
            np.empty((capacity, d_k)),
            np.empty((capacity, d_v)),
            0,
        )

    def __len__(self) -> int:
        """The number of words stored."""
        return self.length

    def append(self, k: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Stores k (n, d_k) and v (n, d_v).

        Returns views of all keys and all values so far.
        """
        end = self.length + len(k)
        if end > len(self.K):
            raise ValueError(f"{end} words do not fit into a cache for {len(self.K)}")
        self.K[self.length : end], self.V[self.length : end] = k, v
        self.length = end
        return self.K[:end], self.V[:end]


def autoregressive_decode_with_cache(
    X_prompt: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    new_tokens: list[np.ndarray],
) -> dict:
    """The prompt (T, d) at once, then one word (d,) after the other,
    each computed only once."""
    T, d_k, d_v = len(X_prompt), W_K.shape[1], W_V.shape[1]
    cache = KVCache(T + len(new_tokens), d_k, d_v)

    K, V = cache.append(X_prompt @ W_K, X_prompt @ W_V)
    scores = X_prompt @ W_Q @ K.T / np.sqrt(d_k)
    later = np.triu(np.ones((T, T), dtype=bool), k=1)
    prefill = softmax_last_axis(np.where(later, -np.inf, scores)) @ V

    outputs = np.empty((len(new_tokens), d_v))
    for i, x in enumerate(np.asarray(token)[None] for token in new_tokens):
        K, V = cache.append(x @ W_K, x @ W_V)
        outputs[i] = (softmax_last_axis(x @ W_Q @ K.T / np.sqrt(d_k)) @ V)[0]
    return {
        "prefill_output": prefill,
        "generated_outputs": outputs,
        "final_cache_len": len(cache),
    }
