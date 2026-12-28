from collections.abc import Iterable

import numpy as np


def degree_errors(
    x: np.ndarray,
    y: np.ndarray,
    degrees: Iterable[int],
    folds: list[tuple[np.ndarray, np.ndarray]],
) -> np.ndarray:
    """The mean squared error on the test rows of each fold, (degrees, folds).

    x, y: (N,).
    """
    ...


def simplest_good_one(errors: np.ndarray) -> tuple[int, int]:
    """The row with the smallest mean, and the first row within one standard error
    of it. errors: (P, K)."""
    ...
