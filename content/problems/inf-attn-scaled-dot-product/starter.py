import numpy as np


def to_additive(mask: np.ndarray) -> np.ndarray:
    """1 or True becomes 0, 0 or False becomes -inf. Same shape."""
    ...


def scaled_dot_product_attention(
    Q: np.ndarray, K: np.ndarray, V: np.ndarray, mask: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Attention with a mask that says 1 where a query may look and 0 where it may not.

    Q: (..., T_q, d_k). K: (..., T_k, d_k). V: (..., T_k, d_v).
    mask: fits (..., T_q, T_k).
    Returns output (..., T_q, d_v) and weights (..., T_q, T_k).
    Who sees nothing gets zeros.
    """
    ...
