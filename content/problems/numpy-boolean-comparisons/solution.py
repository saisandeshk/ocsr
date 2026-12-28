import numpy as np


def good_rows(table: np.ndarray, low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """A mask (N,) of the rows in which every number is there and within the limits
    of its column.

    table: (N, D). low, high: (D,).
    """
    # nan says no to both questions. Asking for what is wrong would let it pass.
    return ((table >= low) & (table <= high)).all(axis=1)


def share_of_gaps(table: np.ndarray) -> np.ndarray:
    """For each column, the share of rows in which the number is missing.

    Returns (D,).
    """
    return np.isnan(table).mean(axis=0)
