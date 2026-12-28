import numpy as np


def _speeds(d):
    return 10000.0 ** (-np.arange(0, d, 2) / d)


def sinusoidal_positional_encoding(T: int, d: int) -> np.ndarray:
    """A row for each position: sines in the even columns, cosines in the odd ones.

    (T, d), d even.
    """
    angles = np.arange(T)[:, None] * _speeds(d)
    pe = np.empty((T, d))
    pe[:, 0::2] = np.sin(angles)
    pe[:, 1::2] = np.cos(angles)
    return pe


def shift_matrix(k: int, d: int) -> np.ndarray:
    """The matrix M, (d, d), with PE[t + k] = PE[t] @ M for every position t."""
    angles = k * _speeds(d)
    sin, cos = np.arange(0, d, 2), np.arange(1, d, 2)
    M = np.zeros((d, d))
    M[sin, sin] = M[cos, cos] = np.cos(angles)
    M[cos, sin] = np.sin(angles)
    M[sin, cos] = -np.sin(angles)
    return M
