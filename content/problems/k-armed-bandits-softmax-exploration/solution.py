import numpy as np


def softmax_probabilities(q_values: np.ndarray, temperature: float) -> np.ndarray:
    """How probable each arm is, the more so the higher its value.

    q_values: (K,). Returns (K,).
    """
    weights = np.exp((q_values - q_values.max()) / temperature)
    return weights / weights.sum()


def temperature_for(q_values: np.ndarray, share: float) -> float:
    """The temperature at which the best arm has the probability `share`.

    q_values: (K,).
    """

    def too_low(temperature: float) -> bool:
        return softmax_probabilities(q_values, temperature).max() > share

    low, high = 0.0, 1.0
    while too_low(high):
        high *= 2
    for _ in range(100):
        middle = (low + high) / 2
        if too_low(middle):
            low = middle
        else:
            high = middle
    return high
