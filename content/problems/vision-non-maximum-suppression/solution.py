import numpy as np

from _load import load_solution

box_iou = load_solution("vision-box-iou").box_iou


def nms(boxes: np.ndarray, scores: np.ndarray, iou_thresh: float) -> list[int]:
    """The indices of the boxes, (N, 4), that stay: the best one first,
    and each throws out those that overlap it."""
    iou = box_iou(boxes, boxes)
    left = np.argsort(-scores, kind="stable")
    keep = []
    while len(left):
        best, rest = left[0], left[1:]
        keep.append(int(best))
        left = rest[iou[best, rest] <= iou_thresh]
    return keep


def nms_per_class(
    boxes: np.ndarray, scores: np.ndarray, classes: np.ndarray, iou_thresh: float
) -> list[int]:
    """The same, but only boxes of the same class, (N,), throw each other out.

    The best one of all comes first.
    """
    keep = []
    for c in np.unique(classes):
        own = np.flatnonzero(classes == c)
        keep += own[nms(boxes[own], scores[own], iou_thresh)].tolist()
    return sorted(keep, key=lambda i: (-scores[i], i))
