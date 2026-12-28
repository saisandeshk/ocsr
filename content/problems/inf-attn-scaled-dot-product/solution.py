import numpy as np


def to_additive(mask: np.ndarray) -> np.ndarray:
    """1 or True becomes 0, 0 or False becomes -inf. Same shape."""
    return np.where(np.asarray(mask) == 0, -np.inf, 0.0)


def scaled_dot_product_attention(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Attention with a mask that says 1 where a query may look and 0 where it may not.

    Q: (..., T_q, d_k). K: (..., T_k, d_k). V: (..., T_k, d_v).
    mask: fits (..., T_q, T_k).
    Returns output (..., T_q, d_v) and weights (..., T_q, T_k).
    Who sees nothing gets zeros.
    """
    scores = Q @ np.swapaxes(K, -2, -1) / np.sqrt(Q.shape[-1])
    if mask is not None:
        scores = scores + to_additive(mask)
    largest = scores.max(axis=-1, keepdims=True)
    e = np.exp(scores - np.where(np.isfinite(largest), largest, 0))
    total = e.sum(axis=-1, keepdims=True)
    weights = e / np.where(total == 0, 1, total)
    return weights @ V, weights
