import numpy as np


def explained_variance_ratio(X: np.ndarray) -> np.ndarray:
    """The share of the variance along each principal direction, the largest first.

    X: (N, D). Returns (min(N, D),).
    """
    if len(X) < 2:
        raise ValueError("A variance needs at least two rows.")
    squares = np.linalg.svd(X - X.mean(axis=0), compute_uv=False) ** 2
    total = squares.sum()
    return squares / total if total > 0 else squares
