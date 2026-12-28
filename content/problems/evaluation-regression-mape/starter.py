import numpy as np


def mape(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """The mean absolute error in percent of the true value. Both (N,)."""
    ...


def best_constant(y: np.ndarray) -> float:
    """The one number whose MAPE as a forecast for all of y, (N,), is smallest."""
    ...
