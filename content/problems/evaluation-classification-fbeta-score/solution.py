import numpy as np

from _load import load_solution

optimize_threshold = load_solution(
    "evaluation-threshold-optimization"
).optimize_threshold


def f_beta(labels: np.ndarray, predictions: np.ndarray, beta: float) -> float:
    """F-beta of the predictions.

    A miss counts beta squared times as much as a false alarm. Both (N,), 0 or 1.
    """
    if beta <= 0:
        raise ValueError("beta has to be above 0")
    hits = np.sum((labels == 1) & (predictions == 1))
    misses, false_alarms = np.sum(labels == 1) - hits, np.sum(predictions == 1) - hits
    if hits == 0:
        return 0.0
    b = beta**2
    return float((1 + b) * hits / ((1 + b) * hits + b * misses + false_alarms))


def best_cut(
    labels: np.ndarray, scores: np.ndarray, beta: float
) -> tuple[float, float]:
    """(threshold, value) for the threshold at which F-beta is largest.

    labels, scores: (N,).
    """
    return optimize_threshold(labels, scores, lambda y, p: f_beta(y, p, beta))
