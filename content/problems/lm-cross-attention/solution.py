import numpy as np

from _load import load_solution

scaled_dot_product_attention = load_solution(
    "seq-attention-scaled-dot-product"
).scaled_dot_product_attention


def cross_attention(
    x_dec: np.ndarray,
    enc: np.ndarray,
    W_q: np.ndarray,
    W_k: np.ndarray,
    W_v: np.ndarray,
    enc_mask: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """What the text being written takes from the text that was read.

    x_dec: (T_dec, d_dec). enc: (T_enc, d_enc). W_q: (d_dec, d_k). W_k: (d_enc, d_k).
    W_v: (d_enc, d_v).
    enc_mask: (T_enc,), 1 for a real word.
    Returns output (T_dec, d_v) and weights (T_dec, T_enc).
    """
    mask = np.where(enc_mask, 0.0, -np.inf)
    return scaled_dot_product_attention(x_dec @ W_q, enc @ W_k, enc @ W_v, mask=mask)
