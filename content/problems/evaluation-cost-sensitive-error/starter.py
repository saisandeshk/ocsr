import numpy as np


def cost_sensitive_error(
    y_true: np.ndarray, y_pred: np.ndarray, cost_matrix: np.ndarray
) -> float:
    """The mean cost of an answer.

    y_true, y_pred: (N,), classes from 0 to K - 1.
    cost_matrix: (K, K), what the answer j costs if the truth is i.
    """
    ...
