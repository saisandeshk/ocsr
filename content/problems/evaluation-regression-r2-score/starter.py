import numpy as np


def r2_score(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """1 minus the squared errors of the model by those of always predicting the mean.

    y_true, y_pred: (N,).
    """
    ...
