import numpy as np


def selu(x: np.ndarray) -> np.ndarray:
    """lambda * x where x is positive, and lambda * alpha * (exp(x) - 1) elsewhere.

    The result has the shape of x.
    """
    ...


def selu_weights(rng: np.random.Generator, fan_in: int, fan_out: int) -> np.ndarray:
    """Normal weights of shape (fan_in, fan_out) for which x @ W has
    the variance of x."""
    ...
