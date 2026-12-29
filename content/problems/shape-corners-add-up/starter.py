import numpy as np


def defects(points: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """What is missing for a full turn at each corner, in radians."""
    ...


def density(points: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """The defect of each corner, divided by a third of the area of its triangles."""
    ...


def total(points: np.ndarray, triangles: np.ndarray) -> int:
    """The sum of all defects in full turns."""
    ...
