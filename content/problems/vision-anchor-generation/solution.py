import numpy as np


def generate_anchors(
    fh: int, fw: int, stride: float, scales: list[float], ratios: list[float]
) -> np.ndarray:
    """Every scale with every ratio (height / width) in the center of each cell
    of a map of fh by fw. Returns (fh * fw * S * R, 4) boxes (x1, y1, x2, y2),
    cell by cell, scale by scale, ratio by ratio."""
    size = np.array([(s / np.sqrt(r), s * np.sqrt(r)) for s in scales for r in ratios])
    shapes = np.concatenate([-size / 2, size / 2], axis=1)
    y, x = np.meshgrid(
        (np.arange(fh) + 0.5) * stride, (np.arange(fw) + 0.5) * stride, indexing="ij"
    )
    centers = np.stack([x, y, x, y], axis=-1).reshape(-1, 1, 4)
    return (centers + shapes).reshape(-1, 4)


def lies_inside(anchors: np.ndarray, height: float, width: float) -> np.ndarray:
    """Which of the anchors, (A, 4), do not reach out of an image of this size.

    Returns (A,) of bool.
    """
    return (anchors[:, :2] >= 0).all(axis=1) & (anchors[:, 2:] <= [width, height]).all(
        axis=1
    )
