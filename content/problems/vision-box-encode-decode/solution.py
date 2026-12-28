import numpy as np


def encode_boxes(gt: np.ndarray, anchors: np.ndarray) -> np.ndarray:
    """The four numbers (dx, dy, dw, dh) that lead from each anchor to its box.

    All (N, 4), boxes as (x1, y1, x2, y2).
    """
    center, size = _center_size(gt)
    center_a, size_a = _center_size(anchors)
    return np.concatenate([(center - center_a) / size_a, np.log(size / size_a)], axis=1)


def decode_boxes(deltas: np.ndarray, anchors: np.ndarray) -> np.ndarray:
    """The boxes (x1, y1, x2, y2) that one gets by applying (dx, dy, dw, dh)
    to the anchors. All (N, 4)."""
    center_a, size_a = _center_size(anchors)
    center = center_a + deltas[:, :2] * size_a
    size = size_a * np.exp(np.minimum(deltas[:, 2:], np.log(62.5)))
    return np.concatenate([center - size / 2, center + size / 2], axis=1)


def _center_size(boxes):
    size = boxes[:, 2:] - boxes[:, :2]
    return boxes[:, :2] + size / 2, size
