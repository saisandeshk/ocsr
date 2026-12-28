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
    ...
