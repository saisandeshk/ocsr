import numpy as np


def expected(counts: np.ndarray) -> np.ndarray:
    """The counts one would expect if rows and columns were independent.

    counts: (R, C). Returns (R, C).
    """
    ...


def chi_square(counts: np.ndarray) -> tuple[float, int]:
    """How far the counts, (R, C), are from independence,
    and about how far chance alone would take them."""
    ...
