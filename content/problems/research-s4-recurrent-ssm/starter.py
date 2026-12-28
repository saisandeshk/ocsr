import numpy as np


def hippo(N: int) -> tuple[np.ndarray, np.ndarray]:
    """The fixed matrix A, (N, N), and the vector B, (N,)."""
    ...


def remember(signal: np.ndarray, N: int) -> np.ndarray:
    """The state of N numbers after all values of the signal have come in,
    one after the other."""
    ...


def recall(state: np.ndarray, T: int) -> np.ndarray:
    """The signal as the state remembers it, (T,)."""
    ...


# Ready to use:


def legendre(s: np.ndarray, N: int) -> np.ndarray:
    return np.polynomial.legendre.legvander(s, N - 1)
