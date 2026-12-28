from collections.abc import Callable

import numpy as np


def noise_loss(
    predict: Callable[[np.ndarray, int], np.ndarray],
    x0: np.ndarray,
    t: int,
    alpha_bars: np.ndarray,
    noise: np.ndarray,
) -> float:
    """The mean squared error of predict(x_t, t) as a guess of the noise that was mixed
    into x0. Both are (N, D)."""
    ...


def best_predictor(
    data: np.ndarray, alpha_bars: np.ndarray
) -> Callable[[np.ndarray, int], np.ndarray]:
    """The function predict(x_t, t) with the lowest loss for the data, (K, D).

    It maps (N, D) to (N, D).
    """
    ...
