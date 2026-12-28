import numpy as np


def lle_weights(X: np.ndarray, k: int, reg: float = 1e-3) -> np.ndarray:
    """How each point is mixed from its k nearest neighbors, (N, N),
    with rows that add up to 1. X: (N, D)."""
    ...


def lle_embedding(W: np.ndarray, dims: int) -> np.ndarray:
    """Points in few dimensions, (N, dims), that are mixed from each other in nearly
    the same way. W: (N, N)."""
    ...
