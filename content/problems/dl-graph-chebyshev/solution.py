import numpy as np


def scaled_laplacian(A: np.ndarray) -> np.ndarray:
    """The Laplacian of a graph, (N, N), stretched and shifted so that its eigenvalues
    lie in [-1, 1]."""
    d = A.sum(axis=1)
    L = np.eye(len(A)) - A / np.sqrt(np.outer(d, d))
    return 2 / np.linalg.eigvalsh(L)[-1] * L - np.eye(len(A))


def chebyshev_conv(X: np.ndarray, L: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Filtered features, (N, C_out).

    X is (N, C_in), L the scaled Laplacian, (N, N), W (K + 1, C_in, C_out).
    """
    out = X @ W[0]
    before, now = X, L @ X
    for weights in W[1:]:
        out = out + now @ weights
        before, now = now, 2 * (L @ now) - before
    return out
