import numpy as np


def turn(axis: np.ndarray, angle: float) -> np.ndarray:
    """The quaternion (w, x, y, z) for a turn around an axis."""
    ...


def times(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """The product of two quaternions: first the turn q, then p."""
    ...


def rotate(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The vector to which the turn q carries v."""
    ...


def axis_angle(q: np.ndarray) -> tuple[np.ndarray, float]:
    """The axis as a unit vector, and the angle between 0 and pi."""
    ...
