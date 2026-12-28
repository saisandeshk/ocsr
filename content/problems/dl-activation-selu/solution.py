import numpy as np

LAMBDA = 1.0507009873554805
ALPHA = 1.6732632423543772


def selu(x: np.ndarray) -> np.ndarray:
    """lambda * x where x is positive, and lambda * alpha * (exp(x) - 1) elsewhere.

    The result has the shape of x.
    """
    return LAMBDA * np.where(x > 0, x, ALPHA * np.expm1(np.minimum(x, 0)))


def selu_weights(rng: np.random.Generator, fan_in: int, fan_out: int) -> np.ndarray:
    """Normal weights of shape (fan_in, fan_out) for which x @ W has
    the variance of x."""
    return rng.normal(0, np.sqrt(1 / fan_in), (fan_in, fan_out))
