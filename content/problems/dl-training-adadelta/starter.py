import numpy as np


def adadelta_step(
    param: np.ndarray,
    grad: np.ndarray,
    square_avg: np.ndarray,
    acc_delta: np.ndarray,
    lr: float,
    rho: float,
    eps: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The new weights, the new mean of squared gradients and the new mean of squared
    steps, all of one shape."""
    ...
