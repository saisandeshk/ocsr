import numpy as np


def fundamental(x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    """The matrix F with x2 F x1 = 0 for the same points in two pictures.

    x1, x2: (N, 2) with N of 8 or more. Returns (3, 3), of rank 2 and length 1.
    """
    ...


def line_distance(F: np.ndarray, x1: np.ndarray, x2: np.ndarray) -> np.ndarray:
    """How far each x2 lies from the line on which its partner x1 puts it, in pixels.

    x1, x2: (N, 2). Returns (N,).
    """
    ...
