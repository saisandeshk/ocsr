import numpy as np


def _margins(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """y * (w x + b) for every row, (N,)."""
    if not np.isin(y, (-1, 1)).all():
        raise ValueError("the labels have to be -1 and 1")
    return y * (X @ w + b)


def svm_objective(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, reg: float
) -> float:
    """reg / 2 times the squared length of w, plus the mean hinge loss.

    X: (N, d). y: (N,), -1 or 1.
    """
    return float(reg / 2 * w @ w + np.maximum(0, 1 - _margins(X, y, w, b)).mean())


def support(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """The row numbers of the examples with a margin of at most 1, ascending."""
    return np.flatnonzero(_margins(X, y, w, b) <= 1 + 1e-9)
