import itertools

import numpy as np


def dual_objective(alpha: np.ndarray, y: np.ndarray, K: np.ndarray) -> float:
    """W(alpha), which the machine maximizes. alpha, y: (N,). K: (N, N)."""
    ...


def improve_pair(
    alpha: np.ndarray, y: np.ndarray, K: np.ndarray, C: float, i: int, j: int
) -> np.ndarray:
    """A copy of alpha with the best allowed values for the rows i and j,
    while all others stay."""
    ...


def smo(y: np.ndarray, K: np.ndarray, C: float, sweeps: int) -> np.ndarray:
    """alpha, (N,), after so many rounds through all pairs of rows, from zeros."""
    ...
