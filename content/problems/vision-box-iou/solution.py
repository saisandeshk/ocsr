import numpy as np


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Intersection over union of every box of a with every box of b.

    a: (N, 4). b: (M, 4). A box is (x1, y1, x2, y2).
    Returns (N, M).
    """
    a, b = a[:, None, :], b[None, :, :]
    start, end = np.maximum(a[..., :2], b[..., :2]), np.minimum(a[..., 2:], b[..., 2:])
    shared = np.clip(end - start, 0, None).prod(axis=-1)
    union = (
        (a[..., 2:] - a[..., :2]).prod(axis=-1)
        + (b[..., 2:] - b[..., :2]).prod(axis=-1)
        - shared
    )
    return shared / np.where(union > 0, union, 1)
