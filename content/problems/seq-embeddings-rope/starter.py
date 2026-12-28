import numpy as np


def compute_rope_angles(seq_len: int, dim: int) -> np.ndarray:
    """The angle of every pair at every position. Returns (seq_len, dim / 2)."""
    ...


def apply_rope(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns neighboring pairs of numbers.

    x (..., seq_len, dim), angles (seq_len, dim / 2). Returns the shape of x.
    """
    ...
