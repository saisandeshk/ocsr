import numpy as np


def entropy(probs: np.ndarray, base: float = 2.0) -> float:
    """The average surprise of a distribution, (K,), in bits for the base 2."""
    p = probs[probs > 0]
    return max(0.0, float(-np.sum(p * np.log(p)) / np.log(base)))


def choices(probs: np.ndarray) -> float:
    """How many equally likely choices are as uncertain as this distribution, (K,)."""
    return 2 ** entropy(probs)
