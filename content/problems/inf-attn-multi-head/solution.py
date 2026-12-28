import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "inf-attn-scaled-dot-product"
).scaled_dot_product_attention


def unpack_qkv(packed: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The matrices for queries, keys and values out of one.

    (d, 3 * d) -> three of (d, d).
    """
    W_Q, W_K, W_V = np.split(packed, 3, axis=1)
    return W_Q, W_K, W_V


def multi_head_attention(
    X: np.ndarray,
    W_Q: np.ndarray,
    W_K: np.ndarray,
    W_V: np.ndarray,
    W_O: np.ndarray,
    n_heads: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """A text attends to itself with several heads. X, result: (T, d).
    W_*: (d, d), inputs as rows.

    mask: (T, T), 1 where a word may look and 0 where it may not,
    the same for all heads.
    """
    T, d = X.shape

    def heads(x):  # (T, d) -> (H, T, d / H)
        return x.reshape(T, n_heads, d // n_heads).transpose(1, 0, 2)

    attended, _ = scaled_dot_product_attention(
        heads(X @ W_Q), heads(X @ W_K), heads(X @ W_V), mask
    )
    return attended.transpose(1, 0, 2).reshape(T, d) @ W_O
