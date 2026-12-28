import numpy as np


def bumps(x: np.ndarray, centers: np.ndarray, width: float) -> np.ndarray:
    """How close each state is to each center, between 0 and 1, (N, K).

    x: (N, D), centers: (K, D).
    """
    ...


def shares(x: np.ndarray, centers: np.ndarray, width: float) -> np.ndarray:
    """The bumps of each state, divided by their sum, (N, K). Every row adds up to 1."""
    ...
