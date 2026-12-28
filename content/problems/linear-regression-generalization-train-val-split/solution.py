from collections.abc import Callable

import numpy as np


def train_val_split(
    input: np.ndarray,
    target: np.ndarray,
    val_fraction: float = 0.2,
    seed: int | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Shuffled and cut in two: (input_train, target_train, input_val, target_val).

    input: (N, D), target: (N,).
    """
    order = np.random.default_rng(seed).permutation(len(input))
    n_val = round(len(input) * val_fraction)
    val, train = order[:n_val], order[n_val:]
    return input[train], target[train], input[val], target[val]


def errors(
    fit: Callable,
    input: np.ndarray,
    target: np.ndarray,
    val_fraction: float = 0.2,
    seed: int | None = None,
) -> tuple[float, float]:
    """The share of wrong labels on rows that the model has seen,
    and on rows that it has not."""
    X, y, X_val, y_val = train_val_split(input, target, val_fraction, seed)
    predict = fit(X, y)
    return float(np.mean(predict(X) != y)), float(np.mean(predict(X_val) != y_val))


# Ready to use:


def by_heart(X: np.ndarray, y: np.ndarray) -> Callable[[np.ndarray], np.ndarray]:
    """Keeps all rows, and answers with the label of the closest one."""

    def predict(X_new: np.ndarray) -> np.ndarray:
        distances = ((X_new[:, None] - X) ** 2).sum(axis=2)
        return y[distances.argmin(axis=1)]

    return predict
