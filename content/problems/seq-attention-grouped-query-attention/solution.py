import numpy as np

from _load import load_solution

split_heads = load_solution("seq-attention-mha-split-heads").split_heads
scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def repeat_kv_heads(x: np.ndarray, num_repeats: int) -> np.ndarray:
    """Puts the copies of every head right after it.

    (B, K, T, d) -> (B, K * num_repeats, T, d).
    """
    return np.repeat(x, num_repeats, axis=1)


def grouped_query_attention(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    num_query_heads: int,
    num_kv_heads: int,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Attention in which neighboring query heads share a head of keys and values.

    With H query heads and K shared heads: query (B, T_q, H * d),
    key and value (B, T_k, K * d).
    mask: fits (B, H, T_q, T_k), is added.
    Returns output (B, H, T_q, d) and weights (B, H, T_q, T_k).
    """
    if num_query_heads % num_kv_heads:
        raise ValueError(
            f"{num_query_heads} query heads cannot share {num_kv_heads} heads evenly"
        )
    per_group = num_query_heads // num_kv_heads
    q = split_heads(query, num_query_heads)
    k, v = (
        repeat_kv_heads(split_heads(x, num_kv_heads), per_group) for x in (key, value)
    )
    return scaled_dot_product_attention(q, k, v, mask=mask)
