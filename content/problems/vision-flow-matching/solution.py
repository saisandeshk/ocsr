from collections.abc import Callable

import numpy as np


def flow_loss(
    predict: Callable[[np.ndarray, np.ndarray], np.ndarray],
    x0: np.ndarray,
    x1: np.ndarray,
    t: np.ndarray,
) -> float:
    """The mean squared error of predict(x_t, t) as the velocity from noise x0
    to picture x1, both (N, D), at t, (N,)."""
    x_t = (1 - t[:, None]) * x0 + t[:, None] * x1
    return float(np.mean((predict(x_t, t) - (x1 - x0)) ** 2))


def flow_sample(
    predict: Callable[[np.ndarray, np.ndarray], np.ndarray], x: np.ndarray, steps: int
) -> np.ndarray:
    """Where the noise x, (N, D), arrives if it follows the velocity predict(x, t)
    from time 0 to 1. Returns (N, D)."""
    for k in range(steps):
        x = x + predict(x, np.full(len(x), k / steps)) / steps
    return x


# Ready to use:


def best_velocity(data: np.ndarray) -> Callable[[np.ndarray, np.ndarray], np.ndarray]:
    """The function predict(x, t) with the lowest loss for the training set
    data, (K, D), for times below 1."""

    def predict(x: np.ndarray, t: np.ndarray) -> np.ndarray:
        rest = 1 - t[:, None]
        scores = -((x[:, None] - t[:, None, None] * data) ** 2).sum(axis=2) / (
            2 * rest**2
        )
        weights = np.exp(scores - scores.max(axis=1, keepdims=True))
        return (weights / weights.sum(axis=1, keepdims=True) @ data - x) / rest

    return predict
