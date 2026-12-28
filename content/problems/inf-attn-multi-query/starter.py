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
    ...
