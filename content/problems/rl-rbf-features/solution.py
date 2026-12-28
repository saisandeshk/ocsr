import numpy as np


def exponents(x: np.ndarray, centers: np.ndarray, width: float) -> np.ndarray:
    """Minus the squared distances over twice the squared width, (N, K)."""
    return -((x[:, None, :] - centers) ** 2).sum(axis=-1) / (2 * width**2)


def bumps(x: np.ndarray, centers: np.ndarray, width: float) -> np.ndarray:
    """How close each state is to each center, between 0 and 1, (N, K).

    x: (N, D), centers: (K, D).
    """
    return np.exp(exponents(x, centers, width))


def shares(x: np.ndarray, centers: np.ndarray, width: float) -> np.ndarray:
    """The bumps of each state, divided by their sum, (N, K). Every row adds up to 1."""
    e = exponents(x, centers, width)
    p = np.exp(e - e.max(axis=1, keepdims=True))
    return p / p.sum(axis=1, keepdims=True)
