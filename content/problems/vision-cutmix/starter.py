import numpy as np


def cutmix_box(
    H: int, W: int, lam: float, cy: int, cx: int
) -> tuple[int, int, int, int]:
    """The rectangle (y1, y2, x1, x2) around (cy, cx) with about 1 - lam of the area,
    cut off at the edges."""
    ...


def cutmix(
    img_a: np.ndarray, img_b: np.ndarray, box: tuple[int, int, int, int]
) -> np.ndarray:
    """A copy of img_a with this rectangle from img_b. (H, W) or (H, W, C)."""
    ...


def adjusted_lambda(box: tuple[int, int, int, int], H: int, W: int) -> float:
    """The share of the image that still comes from img_a."""
    ...
