import numpy as np


def expected(counts: np.ndarray) -> np.ndarray:
    """The counts one would expect if rows and columns were independent.

    counts: (R, C). Returns (R, C).
    """
    return np.outer(counts.sum(axis=1), counts.sum(axis=0)) / counts.sum()


def chi_square(counts: np.ndarray) -> tuple[float, int]:
    """How far the counts, (R, C), are from independence,
    and about how far chance alone would take them."""
    e = expected(counts)
    R, C = counts.shape
    return float(((counts - e) ** 2 / e).sum()), (R - 1) * (C - 1)
