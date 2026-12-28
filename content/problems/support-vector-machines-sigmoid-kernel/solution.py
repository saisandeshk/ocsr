import numpy as np


def sigmoid_kernel(
    X: np.ndarray, Z: np.ndarray, gamma: float = 1.0, coef0: float = 0.0
) -> np.ndarray:
    """tanh(gamma * x · z + coef0) for all pairs of rows, (N, M).

    X: (N, D). Z: (M, D).
    """
    return np.tanh(gamma * X @ Z.T + coef0)


def squared_distances(K: np.ndarray) -> np.ndarray:
    """The squared distances of N points, (N, N), if K, (N, N),
    holds their dot products."""
    own = np.diag(K)
    return own[:, None] + own - 2 * K


def is_kernel(K: np.ndarray) -> bool:
    """Whether the symmetric table K, (N, N), has no negative eigenvalue,
    apart from rounding."""
    values = np.linalg.eigvalsh(K)
    return bool(values.min() >= -1e-10 * np.abs(values).max())
