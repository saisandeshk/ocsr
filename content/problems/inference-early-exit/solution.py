from collections.abc import Iterable

import numpy as np


def exit_points(confidences: np.ndarray, threshold: float) -> np.ndarray:
    """The first exit that is sure enough, or the last one, (N,).

    confidences: (N, E).
    """
    sure = confidences >= threshold
    sure[:, -1] = True
    return sure.argmax(axis=1)


def accuracy_and_cost(
    exits: np.ndarray, correct: np.ndarray, costs: np.ndarray
) -> tuple[float, float]:
    """The share of right answers and the mean cost.

    exits: (N,). correct: (N, E). costs: (E,).
    """
    return float(correct[np.arange(len(exits)), exits].mean()), float(
        costs[exits].mean()
    )


def cheapest_threshold(
    confidences: np.ndarray,
    correct: np.ndarray,
    costs: np.ndarray,
    thresholds: Iterable[float],
    min_accuracy: float,
) -> float:
    """The threshold with the lowest mean cost among those that reach min_accuracy."""
    good = []
    for threshold in thresholds:
        accuracy, cost = accuracy_and_cost(
            exit_points(confidences, threshold), correct, costs
        )
        if accuracy >= min_accuracy:
            good.append((cost, threshold))
    if not good:
        raise ValueError(f"no threshold reaches an accuracy of {min_accuracy}")
    return min(good, key=lambda pair: pair[0])[1]
