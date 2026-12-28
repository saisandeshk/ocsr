import numpy as np


def smoothed_probabilities(counts: np.ndarray, alpha: float = 1.0) -> np.ndarray:
    """The probability of each second symbol after each first one,
    as if each pair had come alpha times more. (V, V)."""
    more = counts + alpha
    return more / more.sum(axis=1, keepdims=True)
