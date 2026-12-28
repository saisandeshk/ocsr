from collections.abc import Callable

import numpy as np


def look_ahead(
    grad: Callable[[np.ndarray], np.ndarray],
    w: np.ndarray,
    lr: float,
    momentum: float,
    steps: int,
) -> np.ndarray:
    """The points at which Nesterov's method measures the gradient, (steps, D),
    from w, (D,), and v = 0."""
    v = np.zeros(len(w))
    points = np.empty((steps, len(w)))
    for t in range(steps):
        points[t] = w - lr * momentum * v
        v = momentum * v + grad(points[t])
        w = w - lr * v
    return points


def nesterov_step(
    w: np.ndarray, g: np.ndarray, v: np.ndarray, lr: float, momentum: float
) -> tuple[np.ndarray, np.ndarray]:
    """The new weights and the new velocity, from the gradient g at the weights w."""
    v = momentum * v + g
    return w - lr * (g + momentum * v), v
