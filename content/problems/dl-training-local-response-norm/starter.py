import numpy as np


def local_response_norm(
    x: np.ndarray, k: float = 2.0, alpha: float = 1e-4, beta: float = 0.75, n: int = 5
) -> np.ndarray:
    """x divided by (k + alpha * s) ** beta, where s sums the squares of the channels up
    to n // 2 away.

    x: (N, C, H, W). The result has the shape of x.
    Raises a ValueError when k, alpha, beta or n is not positive.
    """
    ...
