import numpy as np


def softmax(logits: np.ndarray, temperature: float) -> np.ndarray:
    """The probabilities, (V,), of scores, (V,), at this temperature."""
    weights = np.exp((logits - logits.max()) / temperature)
    return weights / weights.sum()


def temperature_for(logits: np.ndarray, choices: float) -> float:
    """The temperature at which the softmax is worth this many equally
    likely choices."""
    low, high = 1e-4, 1e4
    for _ in range(80):
        middle = (low * high) ** 0.5
        p = softmax(logits, middle)
        p = p[p > 0]
        if np.exp(-np.sum(p * np.log(p))) < choices:
            low = middle
        else:
            high = middle
    return middle
