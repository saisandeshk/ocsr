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
    square_avg = rho * square_avg + (1 - rho) * grad**2
    delta = np.sqrt((acc_delta + eps) / (square_avg + eps)) * grad
    acc_delta = rho * acc_delta + (1 - rho) * delta**2
    return param - lr * delta, square_avg, acc_delta
