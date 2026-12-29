import math

import numpy as np


def radius(errors: np.ndarray, alpha: float) -> float:
    """
    errors: shape (n,), absolute errors on rows that the model has not seen
    returns: the k-th smallest, or infinity if there are fewer than k
    """
    ...


def error_lines(
    X: np.ndarray, y: np.ndarray, x_new: np.ndarray, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    """
    X: shape (n, d). y: shape (n,). x_new: shape (d,)
    returns: a and b, shape (n + 1,), so that row i has the error a[i] + b[i] * z
    if the new row has the target z and is part of the fit
    """
    ...


def prediction_set(
    X: np.ndarray, y: np.ndarray, x_new: np.ndarray, lam: float, alpha: float
) -> list[tuple[float, float]]:
    """returns: the plausible targets of the new row, as intervals (low, high)"""
    ...
