import numpy as np

from _load import load_solution

optimize_threshold = load_solution(
    "evaluation-threshold-optimization"
).optimize_threshold


def f_beta(labels: np.ndarray, predictions: np.ndarray, beta: float) -> float:
    """F-beta of the predictions.

    A miss counts beta squared times as much as a false alarm. Both (N,), 0 or 1.
    """
    ...


def best_cut(
    labels: np.ndarray, scores: np.ndarray, beta: float
) -> tuple[float, float]:
    """(threshold, value) for the threshold at which F-beta is largest.

    labels, scores: (N,).
    """
    ...
