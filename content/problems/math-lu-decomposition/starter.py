import numpy as np


def lu_decompose(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """L with ones on its diagonal and zeros above it, and U with zeros below it,
    so that L U = A. All (N, N)."""
    ...


def lu_solve(L: np.ndarray, U: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x with L U x = b. b: (N,). Returns (N,)."""
    ...
