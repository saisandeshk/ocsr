import numpy as np


def nearest_label(X: np.ndarray, y: np.ndarray, asked: np.ndarray) -> np.ndarray:
    """For each row that is asked, (M, D), the label of the nearest row of X, (N, D).

    y: (N,).
    """
    ...


def generalization_gap(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, y_new: np.ndarray
) -> float:
    """The share of wrong labels on new rows,
    minus the one on the training rows X, y."""
    ...
