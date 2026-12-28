import numpy as np


def resize(grid: np.ndarray, height: int, width: int) -> np.ndarray:
    """A grid of vectors (h, w, D), stretched or shrunk to (height, width, D)."""
    return resize_rows(resize_rows(grid, height).swapaxes(0, 1), width).swapaxes(0, 1)


def resize_rows(grid: np.ndarray, height: int) -> np.ndarray:
    old = len(grid)
    x = np.clip((np.arange(height) + 0.5) * old / height - 0.5, 0, old - 1)
    lower = np.floor(x).astype(int)
    upper = np.minimum(lower + 1, old - 1)
    share = (x - lower)[:, None, None]
    return (1 - share) * grid[lower] + share * grid[upper]


def stretch_positions(
    positions: np.ndarray, old: tuple[int, int], new: tuple[int, int]
) -> np.ndarray:
    """The position vectors for a new grid, (1 + rows * columns, D).
    The first one belongs to no patch and stays.

    positions: (1 + h * w, D). old, new: the rows and columns of the grid.
    """
    D = positions.shape[1]
    grid = resize(positions[1:].reshape(*old, D), *new)
    return np.concatenate([positions[:1], grid.reshape(-1, D)])
