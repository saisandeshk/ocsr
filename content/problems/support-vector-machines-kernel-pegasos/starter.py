import numpy as np


def kernel_pegasos(
    K: np.ndarray, y: np.ndarray, lam: float, iterations: int
) -> np.ndarray:
    """How often each training row was in trouble, (N,).

    K: (N, N), the kernel of all pairs. y: (N,), -1 or 1.
    """
    ...


def scores(
    K_new: np.ndarray, a: np.ndarray, y: np.ndarray, lam: float, iterations: int
) -> np.ndarray:
    """The score of each new point, (M,).

    K_new: (M, N), its kernel with each training row.
    """
    ...
