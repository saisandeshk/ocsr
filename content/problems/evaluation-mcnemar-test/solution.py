import numpy as np


def mcnemar_statistic(
    y_true: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray
) -> float:
    """How unevenly the cases are divided on which only one of two models is right.

    All (N,).
    """
    right_a, right_b = pred_a == y_true, pred_b == y_true
    only_a, only_b = np.sum(right_a & ~right_b), np.sum(right_b & ~right_a)
    if only_a + only_b == 0:
        return 0.0
    return float(max(abs(only_a - only_b) - 1, 0) ** 2 / (only_a + only_b))
