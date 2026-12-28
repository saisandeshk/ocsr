import numpy as np


def gp_predict(
    X: np.ndarray,
    y: np.ndarray,
    X_new: np.ndarray,
    length: float,
    variance: float,
    noise: float,
) -> tuple[np.ndarray, np.ndarray]:
    """(mean, std) of the curve at the new places, (M,) each.

    X: (N, D). y: (N,). X_new: (M, D).
    """
    ...


def log_evidence(
    X: np.ndarray, y: np.ndarray, length: float, variance: float, noise: float
) -> float:
    """How likely the measurements are with these settings, as a logarithm."""
    ...


# Ready to use:


def kernel(A: np.ndarray, B: np.ndarray, length: float, variance: float) -> np.ndarray:
    """How similar the values at two places are, for all pairs of rows, (N, M).

    A: (N, D). B: (M, D).
    """
    squared = ((A[:, None] - B) ** 2).sum(axis=2)
    return variance * np.exp(-squared / (2 * length**2))
