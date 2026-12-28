import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def scaled_dot_product_attention(
    query: np.ndarray,
    key: np.ndarray,
    value: np.ndarray,
    mask: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """What every query takes from the values, and the weights it does it with.

    query: (..., T_q, d_k). key: (..., T_k, d_k). value: (..., T_k, d_v).
    mask: fits (..., T_q, T_k), is added.
    Returns output (..., T_q, d_v) and weights (..., T_q, T_k).
    """
    ...
