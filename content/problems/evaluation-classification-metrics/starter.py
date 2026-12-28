import numpy as np


def precision_recall_f1(
    labels: np.ndarray, predictions: np.ndarray
) -> tuple[float, float, float]:
    """Precision, recall and F1. labels, predictions: (N,), 0 or 1."""
    ...


def roc_curve(
    labels: np.ndarray, scores: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The false and the true positive rate for each threshold, and the thresholds:
    infinity, then all scores downwards.

    labels: (N,), 0 or 1. scores: (N,), higher means more likely 1.
    """
    ...


def auc(fpr: np.ndarray, tpr: np.ndarray) -> float:
    """The area under the curve, with straight lines between its points."""
    ...
