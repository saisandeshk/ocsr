from collections.abc import Iterable

import numpy as np


def exit_points(confidences: np.ndarray, threshold: float) -> np.ndarray:
    """The first exit that is sure enough, or the last one, (N,).

    confidences: (N, E).
    """
    ...


def accuracy_and_cost(
    exits: np.ndarray, correct: np.ndarray, costs: np.ndarray
) -> tuple[float, float]:
    """The share of right answers and the mean cost.

    exits: (N,). correct: (N, E). costs: (E,).
    """
    ...


def cheapest_threshold(
    confidences: np.ndarray,
    correct: np.ndarray,
    costs: np.ndarray,
    thresholds: Iterable[float],
    min_accuracy: float,
) -> float:
    """The threshold with the lowest mean cost among those that reach min_accuracy."""
    ...
