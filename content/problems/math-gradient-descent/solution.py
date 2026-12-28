from collections.abc import Callable

import numpy as np


def descend(
    grad: Callable[[np.ndarray], np.ndarray], x: np.ndarray, rate: float, steps: int
) -> np.ndarray:
    """The path of gradient descent from x, (N,), start included.

    Returns (steps + 1, N).
    """
    path = [x]
    for _ in range(steps):
        path.append(path[-1] - rate * grad(path[-1]))
    return np.stack(path)


def rates(H: np.ndarray) -> tuple[float, float]:
    """The largest and the best learning rate in a valley with the second
    derivatives H, (N, N)."""
    curvature = np.linalg.eigvalsh(H)
    return float(2 / curvature[-1]), float(2 / (curvature[0] + curvature[-1]))
