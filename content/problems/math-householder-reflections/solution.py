import numpy as np


def householder_vector(x: np.ndarray) -> np.ndarray:
    """The v whose mirror sends x to (-s |x|, 0, ..., 0), with s the sign of x[0].

    Both (N,).
    """
    v = x.astype(float)
    v[0] += np.linalg.norm(v) * (1 if x[0] >= 0 else -1)
    return v


def householder_matrix(v: np.ndarray) -> np.ndarray:
    """The mirror as a matrix, (N, N). v: (N,), at a right angle to the mirror."""
    return apply_householder(v, np.eye(len(v)))


def apply_householder(v: np.ndarray, a: np.ndarray) -> np.ndarray:
    """What the mirror makes of a, without building its matrix.

    v: (N,). a and the result: (N,) or (N, K).
    """
    length2 = v @ v
    if length2 == 0:
        return a.astype(float)
    return a - np.multiply.outer(v, 2 / length2 * (v @ a))
