import numpy as np


def svm_objective(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, reg: float
) -> float:
    """reg / 2 times the squared length of w, plus the mean hinge loss.

    X: (N, d). y: (N,), -1 or 1.
    """
    ...


def support(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> np.ndarray:
    """The row numbers of the examples with a margin of at most 1, ascending."""
    ...
