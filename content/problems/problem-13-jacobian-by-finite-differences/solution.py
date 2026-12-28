from collections.abc import Callable

import numpy as np


def jacobian(
    f: Callable[[np.ndarray], np.ndarray], x: np.ndarray, step: float = 6e-6
) -> np.ndarray:
    """The slopes of all M outputs of f along all inputs at x, (N,), from differences.

    Returns (M, N).
    """
    columns = []
    for j in range(len(x)):
        up, down = np.array(x, float), np.array(x, float)
        up[j] += step * max(1, abs(x[j]))
        down[j] -= step * max(1, abs(x[j]))
        columns.append((f(up) - f(down)) / (up[j] - down[j]))
    return np.stack(columns, axis=1)
