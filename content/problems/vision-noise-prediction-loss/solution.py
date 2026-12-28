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
    x_t = np.sqrt(alpha_bars[t]) * x0 + np.sqrt(1 - alpha_bars[t]) * noise
    return float(np.mean((predict(x_t, t) - noise) ** 2))


def best_predictor(
    data: np.ndarray, alpha_bars: np.ndarray
) -> Callable[[np.ndarray, int], np.ndarray]:
    """The function predict(x_t, t) with the lowest loss for the data, (K, D).

    It maps (N, D) to (N, D).
    """

    def predict(x_t: np.ndarray, t: int) -> np.ndarray:
        signal, noise = np.sqrt(alpha_bars[t]), np.sqrt(1 - alpha_bars[t])
        scores = -((x_t[:, None] - signal * data) ** 2).sum(axis=2) / (2 * noise**2)
        weights = np.exp(scores - scores.max(axis=1, keepdims=True))
        guess = weights / weights.sum(axis=1, keepdims=True) @ data
        return (x_t - signal * guess) / noise

    return predict
