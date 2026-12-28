import numpy as np


def to_grid(
    boxes: np.ndarray, classes: np.ndarray, S: int, C: int, size: float
) -> np.ndarray:
    """The array (S, S, 5 + C) that belongs to these boxes, (K, 4) in pixels,
    and their classes, (K,)."""
    ...


def from_grid(
    grid: np.ndarray, size: float, least: float = 0.25
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Boxes (K, 4) in pixels, classes (K,) and scores (K,) of all cells with a score
    of at least `least`, row by row."""
    ...
