import numpy as np


def compute_rope_angles(seq_len: int, dim: int) -> np.ndarray:
    """The angle of every pair at every position. Returns (seq_len, dim / 2)."""
    speed = 10000.0 ** (-np.arange(0, dim, 2) / dim)
    return np.arange(seq_len)[:, None] * speed


def apply_rope(x: np.ndarray, angles: np.ndarray) -> np.ndarray:
    """Turns neighboring pairs of numbers.

    x (..., seq_len, dim), angles (seq_len, dim / 2). Returns the shape of x.
    """
    cos, sin = np.cos(angles), np.sin(angles)
    a, b = x[..., 0::2], x[..., 1::2]
    turned = np.stack([a * cos - b * sin, a * sin + b * cos], axis=-1)
    return turned.reshape(x.shape).astype(x.dtype)
