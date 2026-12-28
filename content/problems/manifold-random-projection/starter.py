import numpy as np


def project(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """k random mixtures of the columns of X, (N, D), that nearly keep all distances.

    Returns (N, k).
    """
    ...


def stretch(X: np.ndarray, Y: np.ndarray) -> tuple[float, float]:
    """The smallest and the largest quotient of a distance in Y, (N, k),
    and the same one in X, (N, D)."""
    ...
