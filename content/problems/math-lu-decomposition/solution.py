import numpy as np


def lu_decompose(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """L with ones on its diagonal and zeros above it, and U with zeros below it,
    so that L U = A. All (N, N)."""
    n = len(A)
    L, U = np.eye(n), A.astype(float)
    for k in range(n):
        for i in range(k + 1, n):
            L[i, k] = U[i, k] / U[k, k]
            U[i] -= L[i, k] * U[k]
    return L, U


def lu_solve(L: np.ndarray, U: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x with L U x = b. b: (N,). Returns (N,)."""
    n = len(b)
    y, x = np.zeros(n), np.zeros(n)
    for i in range(n):
        y[i] = b[i] - L[i] @ y  # what is not known yet is still 0 in y
    for i in reversed(range(n)):
        x[i] = (y[i] - U[i] @ x) / U[i, i]
    return x
