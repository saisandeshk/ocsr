from collections.abc import Callable

import numpy as np

Predict = Callable[[np.ndarray], np.ndarray]
Fit = Callable[[np.ndarray, np.ndarray], Predict]
Folds = list[tuple[np.ndarray, np.ndarray]]


def out_of_fold(X: np.ndarray, y: np.ndarray, folds: Folds, fit: Fit) -> np.ndarray:
    """A prediction for each row from a model that has not seen it.

    X: (N, d). y, result: (N,).
    """
    predictions = np.empty(len(y))
    for train, test in folds:
        predictions[test] = fit(X[train], y[train])(X[test])
    return predictions


def stacking_weights(
    X: np.ndarray, y: np.ndarray, folds: Folds, fits: list[Fit]
) -> np.ndarray:
    """The weights (M,) with which the out-of-fold predictions of the M models
    come closest to y."""
    P = np.column_stack([out_of_fold(X, y, folds, fit) for fit in fits])
    return np.linalg.lstsq(P, y, rcond=None)[0]
