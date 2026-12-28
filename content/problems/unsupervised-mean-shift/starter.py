import numpy as np


def climb(X: np.ndarray, bandwidth: float, steps: int) -> np.ndarray:
    """Where the walkers that start at the points of X, (N, D),
    are after so many steps, (N, D)."""
    ...


def mean_shift(X: np.ndarray, bandwidth: float, steps: int = 300) -> np.ndarray:
    """A label for each point, (N,): the hill that its walker has climbed."""
    ...
