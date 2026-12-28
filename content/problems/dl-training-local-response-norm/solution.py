import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def local_response_norm(
    x: np.ndarray, k: float = 2.0, alpha: float = 1e-4, beta: float = 0.75, n: int = 5
) -> np.ndarray:
    """x divided by (k + alpha * s) ** beta, where s sums the squares of the channels up
    to n // 2 away.

    x: (N, C, H, W). The result has the shape of x.
    Raises a ValueError when k, alpha, beta or n is not positive.
    """
    if min(k, alpha, beta, n) <= 0:
        raise ValueError("k, alpha, beta and n have to be positive")
    half = n // 2
    squares = np.pad(
        x**2, ((0, 0), (half, half), (0, 0), (0, 0))
    )  # zeros where there is no channel
    sums = sliding_window_view(squares, 2 * half + 1, axis=1).sum(axis=-1)
    return x / (k + alpha * sums) ** beta
