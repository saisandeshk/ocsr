import numpy as np


def softmax(Z: np.ndarray) -> np.ndarray:
    """Probabilities from the scores of each row.

    Z: (N, K). Returns (N, K), and every row adds up to 1.
    """
    powers = np.exp(Z - Z.max(axis=1, keepdims=True))
    return powers / powers.sum(axis=1, keepdims=True)


def cce_loss(P: np.ndarray, y_indices: np.ndarray) -> float:
    """The mean of -ln(the probability of the right class).

    P: (N, K). y_indices: (N,), the number of the right class for each row.
    """
    right = P[np.arange(len(P)), y_indices]
    return float(-np.log(np.maximum(right, 1e-12)).mean())
