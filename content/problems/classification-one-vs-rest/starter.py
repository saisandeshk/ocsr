import itertools

import numpy as np


def one_vs_rest(X: np.ndarray, y: np.ndarray, X_new: np.ndarray) -> np.ndarray:
    """The class of each new row, (M,), by K models "this class or not".

    X: (N, D). y: (N,). X_new: (M, D).
    """
    ...


def one_vs_one(X: np.ndarray, y: np.ndarray, X_new: np.ndarray) -> np.ndarray:
    """The class of each new row, (M,), by the votes of one model
    for each pair of classes."""
    ...


# Ready to use:


def fit_line(X: np.ndarray, t: np.ndarray) -> tuple[np.ndarray, float]:
    """(w, b) for the score x · w + b that comes closest to 1 where t is true and to -1
    elsewhere. X: (N, D), t: (N,)."""
    A = np.column_stack([X, np.ones(len(X))])
    *w, b = np.linalg.lstsq(A, np.where(t, 1.0, -1.0), rcond=None)[0]
    return np.array(w), float(b)
