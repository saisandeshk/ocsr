import numpy as np


def box_iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Intersection over union of every box of a with every box of b.

    a: (N, 4). b: (M, 4). A box is (x1, y1, x2, y2).
    Returns (N, M).
    """
    ...
