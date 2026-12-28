import numpy as np


def mcnemar_statistic(
    y_true: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray
) -> float:
    """How unevenly the cases are divided on which only one of two models is right.

    All (N,).
    """
    ...
