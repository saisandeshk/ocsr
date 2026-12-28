import numpy as np

from _load import load_solution

box_iou = load_solution("vision-box-iou").box_iou


def match_anchors(
    anchors: np.ndarray, gt_boxes: np.ndarray, pos_thresh: float, neg_thresh: float
) -> np.ndarray:
    """What each anchor, (A, 4), learns: the index of an object of gt_boxes, (G, 4), -1
    for background, -2 for nothing. Returns (A,)."""
    if len(gt_boxes) == 0:
        return np.full(len(anchors), -1)
    iou = box_iou(anchors, gt_boxes)
    best = iou.max(axis=1)
    out = np.where(
        best >= pos_thresh, iou.argmax(axis=1), np.where(best < neg_thresh, -1, -2)
    )
    for g, a in enumerate(iou.argmax(axis=0)):
        if iou[a, g] > 0:
            out[a] = g
    return out
