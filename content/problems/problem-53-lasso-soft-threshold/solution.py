import numpy as np


def soft_threshold(z: np.ndarray | float, t: float) -> np.ndarray | float:
    """z moved toward 0 by t, and 0 where it is closer than that. Any shape."""
    return z - np.clip(z, -t, t)


def lasso(X: np.ndarray, y: np.ndarray, reg: float, sweeps: int) -> np.ndarray:
    """Weights (d,) after so many rounds in which each weight is set to its best value.

    X: (N, d). y: (N,).
    """
    N, d = X.shape
    w = np.zeros(d)
    residual = y.astype(float)
    size = (X**2).mean(axis=0)
    for _ in range(sweeps):
        for j in np.flatnonzero(size):
            pull = X[:, j] @ residual / N + size[j] * w[j]
            new = soft_threshold(pull, reg) / size[j]
            residual += X[:, j] * (w[j] - new)
            w[j] = new
    return w
