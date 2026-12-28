import numpy as np


def qr_decompose(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Q, (M, N), with axes of length 1 at right angles as columns,
    and a triangle R, (N, N), so that Q R = A.

    A: (M, N). The diagonal of R is positive.
    """
    ...


def solve_with_qr(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x for which A x is closest to b. A: (M, N). b: (M,). Returns (N,)."""
    ...
