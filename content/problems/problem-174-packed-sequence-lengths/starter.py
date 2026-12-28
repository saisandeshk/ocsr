import numpy as np


def row_offsets(lengths: np.ndarray) -> np.ndarray:
    """Where each text starts in the row. lengths (n,). Returns (n,)."""
    ...


def packed_positions(lengths: np.ndarray) -> np.ndarray:
    """The position of every token in its own text. Returns (T,)."""
    ...


def packed_mask(lengths: np.ndarray) -> np.ndarray:
    """True where token i may look at token j: same text, and not after i.

    Returns (T, T).
    """
    ...
