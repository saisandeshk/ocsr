import numpy as np


def scaled_laplacian(A: np.ndarray) -> np.ndarray:
    """The Laplacian of a graph, (N, N), stretched and shifted so that its eigenvalues
    lie in [-1, 1]."""
    ...


def chebyshev_conv(X: np.ndarray, L: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Filtered features, (N, C_out).

    X is (N, C_in), L the scaled Laplacian, (N, N), W (K + 1, C_in, C_out).
    """
    ...
