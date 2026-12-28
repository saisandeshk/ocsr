import math

import numpy as np


def cutmix_box(
    H: int, W: int, lam: float, cy: int, cx: int
) -> tuple[int, int, int, int]:
    """The rectangle (y1, y2, x1, x2) around (cy, cx) with about 1 - lam of the area,
    cut off at the edges."""

    def ends(length, middle):
        half = int(length * math.sqrt(1 - lam)) // 2
        return min(max(middle - half, 0), length), min(max(middle + half, 0), length)

    return *ends(H, cy), *ends(W, cx)


def cutmix(
    img_a: np.ndarray, img_b: np.ndarray, box: tuple[int, int, int, int]
) -> np.ndarray:
    """A copy of img_a with this rectangle from img_b. (H, W) or (H, W, C)."""
    y1, y2, x1, x2 = box
    out = img_a.copy()
    out[y1:y2, x1:x2] = img_b[y1:y2, x1:x2]
    return out


def adjusted_lambda(box: tuple[int, int, int, int], H: int, W: int) -> float:
    """The share of the image that still comes from img_a."""
    y1, y2, x1, x2 = box
    return 1 - (y2 - y1) * (x2 - x1) / (H * W)
