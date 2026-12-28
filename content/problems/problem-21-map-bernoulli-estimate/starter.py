import numpy as np


def map_estimate(good: np.ndarray, bad: np.ndarray, a: float, b: float) -> np.ndarray:
    """The most probable true share of good reviews for each shop, (N,),
    under a Beta(a, b) prior."""
    ...


def best_first(good: np.ndarray, bad: np.ndarray, a: float, b: float) -> np.ndarray:
    """The numbers of the shops, (N,), from the highest estimate to the lowest."""
    ...
