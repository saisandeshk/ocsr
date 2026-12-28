import numpy as np

from _load import load_solution

box_iou = load_solution("vision-box-iou").box_iou


def mark_hits(
    boxes: np.ndarray, scores: np.ndarray, gt_boxes: np.ndarray, iou_thresh: float = 0.5
) -> np.ndarray:
    """Which boxes, (N, 4), are the first to find their object of gt_boxes, (G, 4),
    from the highest score down. Returns (N,) of bool."""
    ...


def average_precision(scores: np.ndarray, is_tp: np.ndarray, n_gt: int) -> float:
    """The area under precision against recall, with its teeth filled,
    for boxes with scores (N,), hits (N,), and n_gt objects."""
    ...
