import numpy as np


def nearest_on_segment(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The point between a and b that is closest to p. p, a, b and the result: (D,)."""
    road = b - a
    length2 = road @ road
    if length2 == 0:
        return a.copy()
    t = np.clip((p - a) @ road / length2, 0, 1)
    return a + t * road
