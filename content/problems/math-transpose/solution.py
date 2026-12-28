import numpy as np


def bought_together(X: np.ndarray) -> np.ndarray:
    """How many orders hold both things, for each pair.

    X: (N, D), of zeros and ones. Returns (D, D).
    """
    return X.T @ X


def best_partner(X: np.ndarray, item: int) -> int:
    """The index of the thing that was most often in an order with this one,
    itself excluded."""
    counts = X[:, item] @ X
    counts[item] = -1
    return int(counts.argmax())
