import numpy as np


def area(corners: np.ndarray) -> float:
    """The area of a polygon, negative if its corners run clockwise. corners: (K, 2)."""
    x, y = corners.T
    return float(x @ np.roll(y, -1) - y @ np.roll(x, -1)) / 2


def area_factor(A: np.ndarray) -> float:
    """By which factor the map A, (2, 2), changes areas.

    Negative if it turns the plane over.
    """
    square = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    return area(square @ A.T)


def undo(A: np.ndarray) -> np.ndarray:
    """The inverse of A, (2, 2). A ValueError if there is none."""
    factor = area_factor(A)
    if factor == 0:
        raise ValueError("the map presses the plane onto a line")
    (a, b), (c, d) = A
    return np.array([[d, -b], [-c, a]]) / factor
