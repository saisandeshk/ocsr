import math

import numpy as np


def _boxes(labels: np.ndarray, predictions: np.ndarray) -> tuple[int, int, int, int]:
    """(TP, TN, FP, FN) as whole numbers of Python, which have no largest value."""
    pairs = ((1, 1), (0, 0), (0, 1), (1, 0))
    tp, tn, fp, fn = (int(np.sum((labels == y) & (predictions == p))) for y, p in pairs)
    return tp, tn, fp, fn


def f1(labels: np.ndarray, predictions: np.ndarray) -> float:
    """The F1 of the class 1. Both (N,), 0 or 1."""
    tp, _, fp, fn = _boxes(labels, predictions)
    return 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 0.0


def mcc(labels: np.ndarray, predictions: np.ndarray) -> float:
    """The correlation of truth and answers, from -1 to 1. Both (N,), 0 or 1."""
    tp, tn, fp, fn = _boxes(labels, predictions)
    product = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
    return (tp * tn - fp * fn) / math.sqrt(product) if product else 0.0
