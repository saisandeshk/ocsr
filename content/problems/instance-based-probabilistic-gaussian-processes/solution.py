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
    K = kernel(X, X, length, variance) + noise * np.eye(len(X))
    alike = kernel(X, X_new, length, variance)
    solved = np.linalg.solve(K, alike)
    rest = variance - (alike * solved).sum(axis=0)
    return solved.T @ y, np.sqrt(np.maximum(rest, 0))


def log_evidence(
    X: np.ndarray, y: np.ndarray, length: float, variance: float, noise: float
) -> float:
    """How likely the measurements are with these settings, as a logarithm."""
    K = kernel(X, X, length, variance) + noise * np.eye(len(X))
    fit = y @ np.linalg.solve(K, y)
    return float(-0.5 * (fit + np.linalg.slogdet(K)[1] + len(X) * np.log(2 * np.pi)))


# Ready to use:


def kernel(A: np.ndarray, B: np.ndarray, length: float, variance: float) -> np.ndarray:
    """How similar the values at two places are, for all pairs of rows, (N, M).

    A: (N, D). B: (M, D).
    """
    squared = ((A[:, None] - B) ** 2).sum(axis=2)
    return variance * np.exp(-squared / (2 * length**2))
