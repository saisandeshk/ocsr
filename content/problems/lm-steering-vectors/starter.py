import numpy as np


def steering_vector(
    pos_acts: np.ndarray, neg_acts: np.ndarray, normalize: bool = True
) -> np.ndarray:
    """The difference of the two means.

    pos_acts (P, d), neg_acts (M, d). Returns (d,).
    """
    ...


def apply_steering(
    resid: np.ndarray, v: np.ndarray, alpha: float, positions: list[int] | None = None
) -> np.ndarray:
    """The stream (T, d) with alpha * v added at the positions, or at all of them."""
    ...


def remove_direction(resid: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The stream (T, d) without its part along v (d,)."""
    ...
