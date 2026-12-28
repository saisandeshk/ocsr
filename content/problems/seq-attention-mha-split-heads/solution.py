import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def split_heads(x: np.ndarray, num_heads: int) -> np.ndarray:
    """Cuts every vector into equal parts, one for each head.

    (B, T, D) -> (B, H, T, D / H).
    """
    B, T, D = x.shape
    if D % num_heads:
        raise ValueError(f"{D} numbers cannot be cut into {num_heads} equal parts")
    return x.reshape(B, T, num_heads, D // num_heads).transpose(0, 2, 1, 3)


def multi_head_attention_per_head(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    num_heads: int,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Every head attends with its own part of the vectors.

    query: (B, T_q, D). key, value: (B, T_k, D).
    mask: fits (B, H, T_q, T_k), is added to the scores.
    Returns output (B, H, T_q, D / H) and weights (B, H, T_q, T_k).
    """
    q, k, v = (split_heads(x, num_heads) for x in (query, key, value))
    return scaled_dot_product_attention(q, k, v, mask=mask)
