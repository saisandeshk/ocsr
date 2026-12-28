import numpy as np


def trace_of_product(A: np.ndarray, B: np.ndarray) -> float:
    """The trace of A @ B for A, (N, D), and B, (D, N), without the product."""
    return float(np.sum(A * B.T))


def parameters_in_use(X: np.ndarray, penalty: float) -> float:
    """How many weights a ridge regression on X, (N, D),
    effectively uses with this penalty."""
    G = X.T @ X
    return float(np.trace(np.linalg.solve(G + penalty * np.eye(len(G)), G)))
