import numpy as np


def nearest_label(X: np.ndarray, y: np.ndarray, asked: np.ndarray) -> np.ndarray:
    """For each row that is asked, (M, D), the label of the nearest row of X, (N, D).

    y: (N,).
    """
    distance = np.sum((asked[:, None, :] - X[None, :, :]) ** 2, axis=2)
    return y[np.argmin(distance, axis=1)]


def generalization_gap(
    X: np.ndarray, y: np.ndarray, X_new: np.ndarray, y_new: np.ndarray
) -> float:
    """The share of wrong labels on new rows,
    minus the one on the training rows X, y."""
    wrong = lambda rows, labels: float(np.mean(nearest_label(X, y, rows) != labels))
    return wrong(X_new, y_new) - wrong(X, y)
