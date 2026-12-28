import numpy as np

from _load import load_solution

box_iou = load_solution("vision-box-iou").box_iou


def match_anchors(
    anchors: np.ndarray, gt_boxes: np.ndarray, pos_thresh: float, neg_thresh: float
) -> np.ndarray:
    """What each anchor, (A, 4), learns: the index of an object of gt_boxes, (G, 4), -1
    for background, -2 for nothing. Returns (A,)."""
    ...
