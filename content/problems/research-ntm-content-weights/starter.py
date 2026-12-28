import numpy as np


def address(
    M: np.ndarray,
    w: np.ndarray,
    key: np.ndarray,
    beta: float,
    gate: float,
    shift: np.ndarray,
    gamma: float,
) -> np.ndarray:
    """The next address (N,): by content or from the last one w (N,),
    moved by at most one row, and sharpened.

    M: (N, D). key: (D,). shift: (3,), the probabilities to go one row back,
    to stay and to go one row on.
    """
    ...


def read(M: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The mean of the rows of M (N, D) with the weights w (N,). Returns (D,)."""
    ...


def write(
    M: np.ndarray, w: np.ndarray, erase: np.ndarray, add: np.ndarray
) -> np.ndarray:
    """The memory (N, D) after erasing and adding at the address w (N,).

    erase, add: (D,).
    """
    ...
