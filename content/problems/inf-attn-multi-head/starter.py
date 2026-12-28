import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "inf-attn-scaled-dot-product"
).scaled_dot_product_attention


def unpack_qkv(packed: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The matrices for queries, keys and values out of one.

    (d, 3 * d) -> three of (d, d).
    """
    ...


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
    ...
