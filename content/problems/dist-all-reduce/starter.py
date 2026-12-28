import numpy as np


def ring_all_reduce(buffers: np.ndarray) -> list[np.ndarray]:
    """What the ranks hold after each step of a ring all-reduce,
    2 * (P - 1) arrays of the shape (P, n).

    buffers: (P, n), the row of each rank. n can be divided by P.
    """
    ...
