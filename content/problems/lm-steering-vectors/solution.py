import numpy as np


def steering_vector(
    pos_acts: np.ndarray, neg_acts: np.ndarray, normalize: bool = True
) -> np.ndarray:
    """The difference of the two means.

    pos_acts (P, d), neg_acts (M, d). Returns (d,).
    """
    v = pos_acts.mean(axis=0) - neg_acts.mean(axis=0)
    length = np.linalg.norm(v)
    return v / length if normalize and length > 0 else v


def apply_steering(
    resid: np.ndarray, v: np.ndarray, alpha: float, positions: list[int] | None = None
) -> np.ndarray:
    """The stream (T, d) with alpha * v added at the positions, or at all of them."""
    where = slice(None) if positions is None else positions
    steered = resid.astype(float)
    steered[where] += alpha * v
    return steered


def remove_direction(resid: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The stream (T, d) without its part along v (d,)."""
    if not v.any():
        return resid.copy()
    along = resid @ v / (v @ v)
    return resid - along[:, None] * v
