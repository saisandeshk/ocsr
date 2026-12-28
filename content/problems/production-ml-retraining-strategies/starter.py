from collections.abc import Callable

import numpy as np

Predict = Callable[[np.ndarray], np.ndarray]


def replay(
    X: np.ndarray,
    y: np.ndarray,
    fit: Callable[[np.ndarray, np.ndarray], Predict],
    every: int,
    window: int,
    delay: int,
) -> np.ndarray:
    """The mean squared error of each day, (T,), nan without a model. X: (T, M, D).
    y: (T, M).

    A new model comes every `every` days, from the newest `window` days whose labels
    are known after `delay` days.
    """
    ...


# Ready to use:


def line(X: np.ndarray, y: np.ndarray) -> Predict:
    """Least squares without a constant."""
    w = np.linalg.lstsq(X, y, rcond=None)[0]
    return lambda X: X @ w
