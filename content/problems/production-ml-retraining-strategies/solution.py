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
    errors = np.full(len(X), np.nan)
    predict, born = None, 0
    for t in range(len(X)):
        known = t - delay + 1
        if known >= window and (predict is None or t - born >= every):
            days = slice(known - window, known)
            predict, born = fit(X[days].reshape(-1, X.shape[2]), y[days].reshape(-1)), t
        if predict is not None:
            errors[t] = np.mean((predict(X[t]) - y[t]) ** 2)
    return errors


# Ready to use:


def line(X: np.ndarray, y: np.ndarray) -> Predict:
    """Least squares without a constant."""
    w = np.linalg.lstsq(X, y, rcond=None)[0]
    return lambda X: X @ w
