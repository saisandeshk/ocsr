import numpy as np

from _load import load_solution

compute_rope_angles = load_solution("seq-embeddings-rope").compute_rope_angles


def compute_rope_angles_scaled(
    seq_len: int, dim: int, scale_factor: float
) -> np.ndarray:
    """The angles when all pairs turn slower by scale_factor. (seq_len, dim / 2)."""
    ...


def compute_rope_angles_ntk(seq_len: int, dim: int, scale_factor: float) -> np.ndarray:
    """The angles when the base grows: the fastest pair stays,
    the slowest is divided by scale_factor. (seq_len, dim / 2)."""
    ...
