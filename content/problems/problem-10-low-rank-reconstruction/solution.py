import numpy as np


def compress(A: np.ndarray, keep: float) -> tuple[int, np.ndarray]:
    """The smallest number of layers that hold this share of the squared entries,
    and their sum. A: (M, N)."""
    U, s, Vt = np.linalg.svd(A, full_matrices=False)
    held = np.cumsum(s**2) / np.sum(s**2)
    k = int(np.searchsorted(held, keep - 1e-9)) + 1
    return k, U[:, :k] * s[:k] @ Vt[:k]
