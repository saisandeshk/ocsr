import numpy as np


def weighted_bce_loss(
    p: np.ndarray, y: np.ndarray, class_weights: dict[int, float]
) -> float:
    """The mean of -ln(the probability of what happened),
    each times the weight of its true class.

    p: the predicted probabilities of a 1. y: the truth, 0 or 1.
    class_weights: {0: ..., 1: ...}.
    """
    happened = np.where(y == 1, p, 1 - p)
    weights = np.where(y == 1, class_weights[1], class_weights[0])
    return float(-np.mean(weights * np.log(np.clip(happened, 1e-12, 1))))
