import numpy as np

from _load import load_solution

box_iou = load_solution("vision-box-iou").box_iou


def mark_hits(
    boxes: np.ndarray, scores: np.ndarray, gt_boxes: np.ndarray, iou_thresh: float = 0.5
) -> np.ndarray:
    """Which boxes, (N, 4), are the first to find their object of gt_boxes, (G, 4),
    from the highest score down. Returns (N,) of bool."""
    hits = np.zeros(len(boxes), dtype=bool)
    if len(gt_boxes) == 0:
        return hits
    iou = box_iou(boxes, gt_boxes)
    taken = set()
    for i in np.argsort(-scores, kind="stable"):
        g = iou[i].argmax()
        if iou[i, g] >= iou_thresh and g not in taken:
            hits[i] = True
            taken.add(g)
    return hits


def average_precision(scores: np.ndarray, is_tp: np.ndarray, n_gt: int) -> float:
    """The area under precision against recall, with its teeth filled,
    for boxes with scores (N,), hits (N,), and n_gt objects."""
    hits = is_tp[np.argsort(-scores, kind="stable")].astype(bool)
    precision = np.cumsum(hits) / np.arange(1, len(hits) + 1)
    best_from_here = np.maximum.accumulate(precision[::-1])[::-1]
    return float(best_from_here[hits].sum() / n_gt)
