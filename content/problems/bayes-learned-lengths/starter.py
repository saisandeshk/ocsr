import numpy as np
from scipy.spatial.distance import cdist


def log_evidence(X: np.ndarray, y: np.ndarray, logs: np.ndarray) -> float:
    """
    X: shape (N, D). y: shape (N,)
    logs: shape (D + 2,), logarithms of the D lengths, the variance and the noise
    """
    ...


def slopes(X: np.ndarray, y: np.ndarray, logs: np.ndarray) -> np.ndarray:
    """returns: shape (D + 2,), the gradient of the log evidence at logs"""
    ...


def learn(X: np.ndarray, y: np.ndarray, start: np.ndarray) -> np.ndarray:
    """
    start: shape (D + 2,), the settings to begin with
    returns: shape (D + 2,), settings at which all slopes are nearly 0
    """
    ...


# Ready to use:


def kernel(A: np.ndarray, B: np.ndarray, logs: np.ndarray) -> np.ndarray:
    """
    A: shape (N, D). B: shape (M, D). logs: shape (D + 2,)
    returns: shape (N, M), how similar the curve is at the places in A and in B
    """
    lengths = np.exp(logs[:-2])
    squared = cdist(A / lengths, B / lengths, "sqeuclidean")
    return np.exp(logs[-2] - squared / 2)


def predict(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, logs: np.ndarray
) -> np.ndarray:
    """returns: shape (M,), the mean of the curve at the new places"""
    K = kernel(X, X, logs) + np.exp(logs[-1]) * np.eye(len(X))
    return kernel(X_new, X, logs) @ np.linalg.solve(K, y)
