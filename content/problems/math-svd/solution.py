import numpy as np


def svd_by_hand(A: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """U, (M, N), the singular values, (N,), the largest first,
    and V transposed, (N, N). A: (M, N) with M >= N."""
    squares, V = np.linalg.eigh(A.T @ A)
    s, V = np.sqrt(squares[::-1]), V[:, ::-1]
    return A @ V / s, s, V.T
