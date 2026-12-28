from collections.abc import Callable

import numpy as np

from _load import load_solution

precision_recall_f1 = load_solution(
    "evaluation-classification-metrics"
).precision_recall_f1


def f1_metric(labels: np.ndarray, predictions: np.ndarray) -> float:
    """The F1 of these predictions. labels, predictions: (N,), 0 or 1."""
    return precision_recall_f1(labels, predictions)[2]


def optimize_threshold(
    labels: np.ndarray,
    scores: np.ndarray,
    metric_fn: Callable[[np.ndarray, np.ndarray], float] = f1_metric,
) -> tuple[float, float]:
    """The threshold at which metric_fn(labels, predictions) is largest,
    and its value there.

    labels: (N,), 0 or 1. scores: (N,).
    """
    best, most = float("nan"), -np.inf
    for threshold in np.unique(
        scores
    ):  # from low to high, so the first of equal ones is the lowest
        value = metric_fn(labels, (scores >= threshold).astype(int))
        if value > most:
            best, most = threshold, value
    return float(best), float(most)
