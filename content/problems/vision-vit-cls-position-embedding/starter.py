import numpy as np


def resize(grid: np.ndarray, height: int, width: int) -> np.ndarray:
    """A grid of vectors (h, w, D), stretched or shrunk to (height, width, D)."""
    ...


def stretch_positions(
    positions: np.ndarray, old: tuple[int, int], new: tuple[int, int]
) -> np.ndarray:
    """The position vectors for a new grid, (1 + rows * columns, D).
    The first one belongs to no patch and stays.

    positions: (1 + h * w, D). old, new: the rows and columns of the grid.
    """
    ...
