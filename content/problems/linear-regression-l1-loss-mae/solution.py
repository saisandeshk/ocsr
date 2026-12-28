import itertools

import numpy as np


def l1_loss(input: np.ndarray, target: np.ndarray) -> float:
    """The mean absolute error of the predictions `input`.

    Both arrays have the same shape.
    """
    return float(np.abs(input - target).mean())


def l1_line(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """(slope, intercept) of a line with the smallest mean absolute error.

    x, y: (N,).
    """
    best, least = (0.0, 0.0), np.inf
    for i, j in itertools.combinations(range(len(x)), 2):
        if x[i] == x[j]:
            continue
        slope = (y[j] - y[i]) / (x[j] - x[i])
        intercept = y[i] - slope * x[i]
        loss = l1_loss(slope * x + intercept, y)
        if loss < least:
            best, least = (float(slope), float(intercept)), loss
    return best
