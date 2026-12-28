import numpy as np

from _load import load_solution

compute_rope_angles = load_solution("seq-embeddings-rope").compute_rope_angles


def compute_rope_angles_scaled(
    seq_len: int, dim: int, scale_factor: float
) -> np.ndarray:
    """The angles when all pairs turn slower by scale_factor. (seq_len, dim / 2)."""
    return compute_rope_angles(seq_len, dim) / scale_factor


def compute_rope_angles_ntk(seq_len: int, dim: int, scale_factor: float) -> np.ndarray:
    """The angles when the base grows: the fastest pair stays,
    the slowest is divided by scale_factor. (seq_len, dim / 2)."""
    base = 10000 * scale_factor ** (dim / (dim - 2))
    speed = base ** (-np.arange(0, dim, 2) / dim)
    return np.arange(seq_len)[:, None] * speed
