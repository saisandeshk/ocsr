import numpy as np


def measured(
    X: np.ndarray, Y: np.ndarray, H: int, rng: np.random.Generator
) -> np.ndarray:
    """The mean product of the outputs of H random ReLU units.

    X: (M, D), Y: (N, D). Returns (M, N).
    """
    ...


def infinite(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """What this becomes for infinitely many units.

    X: (M, D), Y: (N, D). Returns (M, N).
    """
    ...
