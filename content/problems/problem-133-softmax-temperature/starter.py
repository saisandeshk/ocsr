import numpy as np


def softmax(logits: np.ndarray, temperature: float) -> np.ndarray:
    """The probabilities, (V,), of scores, (V,), at this temperature."""
    ...


def temperature_for(logits: np.ndarray, choices: float) -> float:
    """The temperature at which the softmax is worth this many equally
    likely choices."""
    ...
