import numpy as np


def attention_weights(scores: np.ndarray, real: np.ndarray | None = None) -> np.ndarray:
    """A softmax along the last axis over the real words only.

    scores, result: (..., J). real: fits, booleans.
    """
    if real is not None:
        scores = np.where(real, scores, -np.inf)
    largest = scores.max(axis=-1, keepdims=True)
    e = np.exp(scores - np.where(np.isfinite(largest), largest, 0))
    total = e.sum(axis=-1, keepdims=True)
    return np.divide(e, total, out=np.zeros_like(e), where=total > 0)
