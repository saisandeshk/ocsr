import numpy as np


def attention_weights(scores: np.ndarray, real: np.ndarray | None = None) -> np.ndarray:
    """A softmax along the last axis over the real words only.

    scores, result: (..., J). real: fits, booleans.
    """
    ...
