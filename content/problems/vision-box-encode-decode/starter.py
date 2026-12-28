import numpy as np


def encode_boxes(gt: np.ndarray, anchors: np.ndarray) -> np.ndarray:
    """The four numbers (dx, dy, dw, dh) that lead from each anchor to its box.

    All (N, 4), boxes as (x1, y1, x2, y2).
    """
    ...


def decode_boxes(deltas: np.ndarray, anchors: np.ndarray) -> np.ndarray:
    """The boxes (x1, y1, x2, y2) that one gets by applying (dx, dy, dw, dh)
    to the anchors. All (N, 4)."""
    ...
