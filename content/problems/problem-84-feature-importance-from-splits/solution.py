from collections.abc import Callable

import numpy as np


def importance(
    predict: Callable[[np.ndarray], np.ndarray],
    X: np.ndarray,
    y: np.ndarray,
    repeats: int,
    seed: int | None = None,
) -> np.ndarray:
    """How much the mean squared error rises when each column is shuffled, (d,).

    X: (N, d). y: (N,).
    """
    rng = np.random.default_rng(seed)

    def error(rows):
        return np.mean((predict(rows) - y) ** 2)

    def shuffled(j):
        rows = X.copy()
        rows[:, j] = rng.permutation(X[:, j])
        return rows

    broken = [
        np.mean([error(shuffled(j)) for _ in range(repeats)]) for j in range(X.shape[1])
    ]
    return np.array(broken) - error(X)
