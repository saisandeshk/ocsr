import numpy as np


def to_grid(
    boxes: np.ndarray, classes: np.ndarray, S: int, C: int, size: float
) -> np.ndarray:
    """The array (S, S, 5 + C) that belongs to these boxes, (K, 4) in pixels,
    and their classes, (K,)."""
    grid = np.zeros((S, S, 5 + C))
    for (x1, y1, x2, y2), c in zip(boxes, classes):
        x, y = (x1 + x2) / 2 * S / size, (y1 + y2) / 2 * S / size  # in cells
        column, row = min(int(x), S - 1), min(int(y), S - 1)
        grid[row, column] = 0
        grid[row, column, :5] = (
            x - column,
            y - row,
            (x2 - x1) / size,
            (y2 - y1) / size,
            1,
        )
        grid[row, column, 5 + c] = 1
    return grid


def from_grid(
    grid: np.ndarray, size: float, least: float = 0.25
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Boxes (K, 4) in pixels, classes (K,) and scores (K,) of all cells with a score
    of at least `least`, row by row."""
    scores = grid[:, :, 4] * grid[:, :, 5:].max(axis=2)
    rows, columns = np.nonzero(scores >= least)
    cells = grid[rows, columns]
    center = (np.stack([columns, rows], axis=1) + cells[:, :2]) * size / len(grid)
    half = cells[:, 2:4] * size / 2
    boxes = np.concatenate([center - half, center + half], axis=1)
    return boxes, cells[:, 5:].argmax(axis=1), scores[rows, columns]
