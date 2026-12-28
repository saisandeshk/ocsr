import numpy as np


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """1 minus the squared errors of the model by those of always predicting the mean.

    y_true, y_pred: (N,).
    """
    y, predicted = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    if y.shape != predicted.shape:
        raise ValueError(
            f"The targets have the shape {y.shape}, the predictions {predicted.shape}."
        )
    if (y == y[0]).all():
        raise ValueError("All targets are equal, so there is nothing to explain.")
    return float(1 - np.sum((y - predicted) ** 2) / np.sum((y - y.mean()) ** 2))
