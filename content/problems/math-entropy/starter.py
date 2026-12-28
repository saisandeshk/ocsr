import numpy as np


def entropy(probs: np.ndarray, base: float = 2.0) -> float:
    """The average surprise of a distribution, (K,), in bits for the base 2."""
    ...


def choices(probs: np.ndarray) -> float:
    """How many equally likely choices are as uncertain as this distribution, (K,)."""
    ...
