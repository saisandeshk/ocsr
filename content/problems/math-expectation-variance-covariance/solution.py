import numpy as np


def expectation(values: np.ndarray, probabilities: np.ndarray) -> float:
    """The average of the values, each weighed by its probability. Both (K,)."""
    return float(values @ probabilities)


def variance(values: np.ndarray, probabilities: np.ndarray) -> float:
    """The average squared distance from the expectation. Both (K,)."""
    return expectation(
        (values - expectation(values, probabilities)) ** 2, probabilities
    )


def covariance(x: np.ndarray, y: np.ndarray, ddof: int = 0) -> float:
    """How far measured pairs move together. x, y: (n,). Divided by n - ddof."""
    return float((x - x.mean()) @ (y - y.mean()) / (len(x) - ddof))


def correlation(x: np.ndarray, y: np.ndarray) -> float:
    """The covariance without units, between -1 and 1. x, y: (n,)."""
    return covariance(x, y) / (covariance(x, x) * covariance(y, y)) ** 0.5
