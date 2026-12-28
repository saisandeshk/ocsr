import numpy as np


def dropout(x: np.ndarray, p: float, rng: np.random.Generator) -> np.ndarray:
    """x with each entry set to 0 with the probability p,
    and all others divided by 1 - p."""
    ...


def noise(weights: np.ndarray, values: np.ndarray, p: float) -> np.ndarray:
    """The standard deviation of weights @ values, (d,), if dropout acts on the weights.

    weights: (T,). values: (T, d).
    """
    ...
