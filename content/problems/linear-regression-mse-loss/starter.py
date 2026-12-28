import numpy as np


def mse_loss(
    input: np.ndarray, target: np.ndarray, reduction: str = "mean"
) -> float | np.ndarray:
    """The squared errors of the predictions: their mean, their sum,
    or with "none" all of them.

    input, target: any shape, but the same one.
    """
    ...
