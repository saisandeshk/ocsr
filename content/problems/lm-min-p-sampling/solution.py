import numpy as np


def min_p_filter(probs: np.ndarray, min_p: float) -> np.ndarray:
    """The tokens at least min_p times as likely as the best of their row, scaled to 1.
    All others get 0.

    probs: (V,) or (B, V). Returns the same shape.
    """
    bar = min_p * probs.max(axis=-1, keepdims=True)
    kept = np.where(probs >= bar, probs, 0.0)
    return kept / kept.sum(axis=-1, keepdims=True)
