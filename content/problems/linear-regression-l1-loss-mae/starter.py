import itertools

import numpy as np


def l1_loss(input: np.ndarray, target: np.ndarray) -> float:
    """The mean absolute error of the predictions `input`.

    Both arrays have the same shape.
    """
    ...


def l1_line(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """(slope, intercept) of a line with the smallest mean absolute error.

    x, y: (N,).
    """
    ...
