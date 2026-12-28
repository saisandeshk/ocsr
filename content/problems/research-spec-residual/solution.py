import numpy as np


def residual_distribution(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """From what the next token is drawn after a drafted one was thrown away.

    p: (V,), the probabilities of the large model. q: (V,), those of the small one.
    Returns (V,).
    """
    left = np.maximum(p - q, 0.0)
    total = left.sum()
    return left / total if total > 0 else p.copy()
