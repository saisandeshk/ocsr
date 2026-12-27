import numpy as np


def expectation(values: np.ndarray, probabilities: np.ndarray) -> float:
    """The average of the values, each weighed by its probability. Both (K,)."""
    ...


def variance(values: np.ndarray, probabilities: np.ndarray) -> float:
    """The average squared distance from the expectation. Both (K,)."""
    ...


def covariance(x: np.ndarray, y: np.ndarray, ddof: int = 0) -> float:
    """How far measured pairs move together. x, y: (n,). Divided by n - ddof."""
    ...


def correlation(x: np.ndarray, y: np.ndarray) -> float:
    """The covariance without units, between -1 and 1. x, y: (n,)."""
    ...
