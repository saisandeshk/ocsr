import numpy as np


def covariance(X: np.ndarray) -> np.ndarray:
    """How the columns of X, (N, D), move together. Returns (D, D), divided by N - 1."""
    Z = X - X.mean(axis=0)
    return Z.T @ Z / (len(X) - 1)


def risk(C: np.ndarray, w: np.ndarray) -> float:
    """The standard deviation of a mix with the weights w, (D,),
    of things with the covariance C, (D, D)."""
    return float(np.sqrt(max(w @ C @ w, 0)))
