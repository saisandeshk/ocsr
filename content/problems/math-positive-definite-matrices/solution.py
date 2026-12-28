import numpy as np


def cholesky(C: np.ndarray) -> np.ndarray:
    """The lower triangle L with L L^T = C, both (N, N).

    A ValueError if C is not positive definite.
    """
    L = np.zeros(C.shape)
    for j in range(len(C)):
        rest = C[j:, j] - L[j:, :j] @ L[j, :j]
        if rest[0] <= 1e-12:
            raise ValueError("the matrix is not positive definite")
        L[j:, j] = rest / np.sqrt(rest[0])
    return L
