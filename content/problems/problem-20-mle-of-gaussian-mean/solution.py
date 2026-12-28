import numpy as np


def best_estimate(values: np.ndarray, sds: np.ndarray) -> tuple[float, float]:
    """The most likely true value behind measurements with these standard
    deviations, (N,), and its own."""
    w = 1 / sds**2
    return float(values @ w / w.sum()), float(w.sum() ** -0.5)
