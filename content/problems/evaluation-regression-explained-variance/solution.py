import numpy as np


def split_error(y: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    """(shift, stretch, scatter), which add up to the mean squared error
    of the predictions p. Both (N,)."""
    product = np.mean((y - y.mean()) * (p - p.mean()))
    spread = p.std()
    r = product / (y.std() * spread) if spread > 0 else 0.0
    shift = (p.mean() - y.mean()) ** 2
    stretch = (spread - r * y.std()) ** 2
    scatter = (1 - r**2) * y.var()
    return float(shift), float(stretch), float(scatter)


def explained_variance(y: np.ndarray, p: np.ndarray) -> float:
    """1 for errors that are all the same, 0 for predictions that say nothing."""
    return float(1 - np.var(y - p) / np.var(y))
