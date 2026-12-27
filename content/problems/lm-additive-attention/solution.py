import numpy as np

from _load import load_solution

softmax_last_axis = load_solution("seq-attention-softmax-last-axis").softmax_last_axis


def additive_attention(
    query: np.ndarray, keys: np.ndarray, W_q: np.ndarray, W_k: np.ndarray, v: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The mean of the keys, weighted by the scores of a small network.

    query: (d_q,). keys: (T, d_k). W_q: (d_q, a). W_k: (d_k, a). v: (a,).
    Returns context (d_k,) and weights (T,).
    """
    scores = np.tanh(query @ W_q + keys @ W_k) @ v
    weights = softmax_last_axis(scores)
    return weights @ keys, weights
