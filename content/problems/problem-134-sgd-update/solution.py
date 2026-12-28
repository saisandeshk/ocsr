import numpy as np


def update(W: np.ndarray, ids: np.ndarray, grads: np.ndarray, rate: float) -> None:
    """Moves the rows of W, (V, D), against their gradients, in place.
    ids: row numbers of any shape. grads: the same shape with D at the end."""
    np.subtract.at(W, ids, rate * grads)
