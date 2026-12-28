import numpy as np


def flash_attention(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    block_size: int,
    mask: np.ndarray | None = None,
) -> np.ndarray:
    """The output of attention, computed over one block of keys after another.

    query: (..., T_q, d_k). key: (..., T_k, d_k). value: (..., T_k, d_v).
    mask: fits (..., T_q, T_k), is added.
    """
    ...
