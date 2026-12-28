import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def multi_query_attention(
    X: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    W_O: np.ndarray,
    n_heads: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """Attention in which all heads look into the same keys and values.

    X: (T, D). W_Q: (D, H * d). W_K, W_V: (D, d). W_O: (H * d, D).
    mask: (T, T), 0 where a query may not look.
    Returns (T, D).
    """
    T, d = len(X), W_K.shape[1]
    Q = (X @ W_Q).reshape(T, n_heads, d).swapaxes(0, 1)  # (H, T, d)
    K, V = X @ W_K, X @ W_V  # (T, d), the same for every head
    scores = Q @ K.T / np.sqrt(d)
    if mask is not None:
        scores = np.where(np.asarray(mask) == 0, -np.inf, scores)
    heads = softmax_last_axis(scores) @ V  # (H, T, d)
    return heads.swapaxes(0, 1).reshape(T, n_heads * d) @ W_O
