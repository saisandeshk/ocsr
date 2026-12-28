import numpy as np


def matmul(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The matrix product of a and b, written out.

    a: (..., m, n) and b: (..., n, p). The result is (..., m, p).
    A vector (n,) counts as a row on the left and as a column on the right,
    and leaves no axis in the result.
    """
    ...
