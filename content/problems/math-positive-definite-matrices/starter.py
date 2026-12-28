import numpy as np


def cholesky(C: np.ndarray) -> np.ndarray:
    """The lower triangle L with L L^T = C, both (N, N).

    A ValueError if C is not positive definite.
    """
    ...
