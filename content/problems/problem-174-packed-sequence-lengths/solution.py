import numpy as np


def row_offsets(lengths: np.ndarray) -> np.ndarray:
    """Where each text starts in the row. lengths (n,). Returns (n,)."""
    if np.any(lengths < 0):
        raise ValueError("a text cannot have a negative length")
    return np.cumsum(lengths) - lengths


def packed_positions(lengths: np.ndarray) -> np.ndarray:
    """The position of every token in its own text. Returns (T,)."""
    return np.arange(lengths.sum()) - np.repeat(row_offsets(lengths), lengths)


def packed_mask(lengths: np.ndarray) -> np.ndarray:
    """True where token i may look at token j: same text, and not after i.

    Returns (T, T).
    """
    text = np.repeat(np.arange(len(lengths)), lengths)
    return np.tril(text[:, None] == text)
