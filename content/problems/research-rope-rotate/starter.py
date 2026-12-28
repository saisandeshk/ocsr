import numpy as np


def turn_neighbors(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns the pairs (0, 1), (2, 3), ... of each row.

    x: (T, d). angles: (T, d / 2).
    """
    ...


def turn_halves(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns the pairs (0, d / 2), (1, d / 2 + 1), ... of each row.

    x: (T, d). angles: (T, d / 2).
    """
    ...


def convert(W: np.ndarray, heads: int) -> np.ndarray:
    """The rows of W, (heads * d, D), in the order that turn_halves needs instead
    of turn_neighbors."""
    ...
