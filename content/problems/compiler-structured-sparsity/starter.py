import numpy as np


def squeeze(W: np.ndarray, n: int = 2, m: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """The n largest weights of each group of m, and their places in the group.

    W: (R, C). Both: (R, C / m, n).
    """
    ...


def product(
    values: np.ndarray, places: np.ndarray, x: np.ndarray, m: int = 4
) -> np.ndarray:
    """The matrix that was squeezed, times x: (C,) -> (R,),
    with only the products of the weights that were kept."""
    ...
