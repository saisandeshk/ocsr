from collections.abc import Callable

import numpy as np


def jacobian(
    f: Callable[[np.ndarray], np.ndarray], x: np.ndarray, step: float = 6e-6
) -> np.ndarray:
    """The slopes of all M outputs of f along all inputs at x, (N,), from differences.

    Returns (M, N).
    """
    ...
