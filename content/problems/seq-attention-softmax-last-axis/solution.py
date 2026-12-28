import numpy as np


def softmax_last_axis(Z: np.ndarray) -> np.ndarray:
    """Turns every row along the last axis of Z into weights that add up to 1.

    Z: (..., n), any number of axes before the last. The result has the same shape.
    """
    # Only the differences within a row count, so its largest score may be 0:
    # then no exponent is above 0.
    shifted = Z - Z.max(axis=-1, keepdims=True)
    e = np.exp(shifted)
    return e / e.sum(axis=-1, keepdims=True)
