import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "inf-attn-scaled-dot-product"
).scaled_dot_product_attention


def grouped_query_attention(
    X: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    W_O: np.ndarray,
    n_heads: int,
    n_kv_heads: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """A text attends to itself, and neighboring query heads share a head of keys
    and values, without a copy.

    X, result: (T, d). With H query heads, K shared heads and w = d / H: W_Q (d, H * w),
    W_K and W_V (d, K * w), W_O (d, d).
    mask: (T, T), 1 where a word may look and 0 where it may not.
    """
    ...
