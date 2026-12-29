import numpy as np


def turn(axis: np.ndarray, angle: float) -> np.ndarray:
    """The quaternion (w, x, y, z) for a turn around an axis."""
    axis = np.asarray(axis, float)
    return np.append(np.cos(angle / 2), np.sin(angle / 2) * axis / np.linalg.norm(axis))


def times(p: np.ndarray, q: np.ndarray) -> np.ndarray:
    """The product of two quaternions: first the turn q, then p."""
    a, v = p[0], np.asarray(p[1:], float)
    b, w = q[0], np.asarray(q[1:], float)
    return np.append(a * b - v @ w, a * w + b * v + np.cross(v, w))


def rotate(q: np.ndarray, v: np.ndarray) -> np.ndarray:
    """The vector to which the turn q carries v."""
    back = np.asarray(q, float) * [1, -1, -1, -1]
    return times(times(q, np.append(0.0, v)), back)[1:]


def axis_angle(q: np.ndarray) -> tuple[np.ndarray, float]:
    """The axis as a unit vector, and the angle between 0 and pi."""
    q = np.asarray(q, float)
    if q[0] < 0:
        q = -q
    length = np.linalg.norm(q[1:])
    return q[1:] / length, float(2 * np.arctan2(length, q[0]))
