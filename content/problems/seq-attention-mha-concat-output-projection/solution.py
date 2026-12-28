import numpy as np

from _load import load_solution

multi_head_attention_per_head = load_solution(
    "seq-attention-mha-split-heads"
).multi_head_attention_per_head


def concat_heads(x: np.ndarray) -> np.ndarray:
    """Puts the parts of all heads side by side again. (B, H, T, d) -> (B, T, H * d)."""
    B, H, T, d = x.shape
    return x.transpose(0, 2, 1, 3).reshape(B, T, H * d)


def multi_head_attention(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    num_heads: int,
    weight_o: np.ndarray,
    bias_o: np.ndarray,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Attention with several heads and the layer that mixes them.

    query: (B, T_q, D). key, value: (B, T_k, D). weight_o: (D, D), outputs first.
    bias_o: (D,).
    mask: fits (B, H, T_q, T_k), is added.
    Returns output (B, T_q, D) and weights (B, H, T_q, T_k).
    """
    heads, weights = multi_head_attention_per_head(
        query, key, value, num_heads, mask=mask
    )
    return concat_heads(heads) @ weight_o.T + bias_o, weights
