import numpy as np


def sinusoidal_positional_encoding(T: int, d: int) -> np.ndarray:
    """A row for each position: sines in the even columns, cosines in the odd ones.

    (T, d), d even.
    """
    ...


def shift_matrix(k: int, d: int) -> np.ndarray:
    """The matrix M, (d, d), with PE[t + k] = PE[t] @ M for every position t."""
    ...
