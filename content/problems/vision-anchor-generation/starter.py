import numpy as np


def generate_anchors(
    fh: int, fw: int, stride: float, scales: list[float], ratios: list[float]
) -> np.ndarray:
    """Every scale with every ratio (height / width) in the center of each cell
    of a map of fh by fw. Returns (fh * fw * S * R, 4) boxes (x1, y1, x2, y2),
    cell by cell, scale by scale, ratio by ratio."""
    ...


def lies_inside(anchors: np.ndarray, height: float, width: float) -> np.ndarray:
    """Which of the anchors, (A, 4), do not reach out of an image of this size.

    Returns (A,) of bool.
    """
    ...
