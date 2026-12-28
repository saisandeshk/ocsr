import math

import numpy as np


def polynomial_kernel(
    X: np.ndarray, Z: np.ndarray, degree: int = 2, coef0: float = 1.0
) -> np.ndarray:
    """(x · z + coef0) ** degree for all pairs of rows, (N, M). X: (N, D). Z: (M, D)."""
    ...


def expand(X: np.ndarray) -> np.ndarray:
    """The columns whose dot products are the kernel of degree 2
    with coef0 = 1: (N, (D + 1)(D + 2) / 2)."""
    ...


def how_many(D: int, degree: int) -> int:
    """The number of products of up to `degree` of D columns, with the constant."""
    ...
