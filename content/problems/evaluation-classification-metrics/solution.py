import numpy as np


def precision_recall_f1(
    labels: np.ndarray, predictions: np.ndarray
) -> tuple[float, float, float]:
    """Precision, recall and F1. labels, predictions: (N,), 0 or 1."""
    hits = np.sum((predictions == 1) & (labels == 1))
    precision = hits / max(np.sum(predictions == 1), 1)
    recall = hits / max(np.sum(labels == 1), 1)
    f1 = 2 * precision * recall / (precision + recall) if hits else 0.0
    return float(precision), float(recall), float(f1)


def roc_curve(
    labels: np.ndarray, scores: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The false and the true positive rate for each threshold, and the thresholds:
    infinity, then all scores downwards.

    labels: (N,), 0 or 1. scores: (N,), higher means more likely 1.
    """
    order = np.argsort(-scores)
    sick, falling = labels[order] == 1, scores[order]
    # Equal scores are alarmed together: a point stands only behind the last of them.
    last = np.append(np.flatnonzero(np.diff(falling)), len(falling) - 1)

    def rate(who):
        return np.append(0.0, np.cumsum(who)[last] / max(who.sum(), 1))

    return rate(~sick), rate(sick), np.append(np.inf, falling[last])


def auc(fpr: np.ndarray, tpr: np.ndarray) -> float:
    """The area under the curve, with straight lines between its points."""
    order = np.argsort(fpr, kind="stable")
    return float(np.trapezoid(tpr[order], fpr[order]))
