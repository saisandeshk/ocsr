import numpy as np


def _check(y: np.ndarray) -> None:
    if (y <= 0).any():
        raise ValueError("a percentage needs true values above 0")


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """The mean absolute error in percent of the true value. Both (N,)."""
    if y_true.shape != y_pred.shape:
        raise ValueError("the shapes differ")
    _check(y_true)
    return float(100 * np.mean(np.abs(y_true - y_pred) / y_true))


def best_constant(y: np.ndarray) -> float:
    """The one number whose MAPE as a forecast for all of y, (N,), is smallest."""
    _check(y)
    values = np.sort(y)
    so_far = np.cumsum(1 / values)
    return float(values[np.argmax(so_far >= so_far[-1] * (0.5 - 1e-12))])
