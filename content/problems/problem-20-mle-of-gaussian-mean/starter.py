import numpy as np


def best_estimate(values: np.ndarray, sds: np.ndarray) -> tuple[float, float]:
    """The most likely true value behind measurements with these standard
    deviations, (N,), and its own."""
    ...
