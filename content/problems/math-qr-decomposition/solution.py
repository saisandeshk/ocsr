import numpy as np


def qr_decompose(A: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Q, (M, N), with axes of length 1 at right angles as columns,
    and a triangle R, (N, N), so that Q R = A.

    A: (M, N). The diagonal of R is positive.
    """
    Q, R = A.astype(float), np.zeros((A.shape[1], A.shape[1]))
    for j in range(len(R)):
        for i in range(j):
            R[i, j] = Q[:, i] @ Q[:, j]
            Q[:, j] -= R[i, j] * Q[:, i]
        R[j, j] = np.linalg.norm(Q[:, j])
        Q[:, j] /= R[j, j]
    return Q, R


def solve_with_qr(A: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The x for which A x is closest to b. A: (M, N). b: (M,). Returns (N,)."""
    Q, R = qr_decompose(A)
    c, x = Q.T @ b, np.zeros(len(R))
    for i in reversed(range(len(R))):
        x[i] = (c[i] - R[i] @ x) / R[i, i]
    return x
