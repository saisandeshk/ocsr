import numpy as np


def softmax_probabilities(q_values: np.ndarray, temperature: float) -> np.ndarray:
    """How probable each arm is, the more so the higher its value.

    q_values: (K,). Returns (K,).
    """
    ...


def temperature_for(q_values: np.ndarray, share: float) -> float:
    """The temperature at which the best arm has the probability `share`.

    q_values: (K,).
    """
    ...
