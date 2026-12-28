import numpy as np


def weighted_bce_loss(
    p: np.ndarray, y: np.ndarray, class_weights: dict[int, float]
) -> float:
    """The mean of -ln(the probability of what happened),
    each times the weight of its true class.

    p: the predicted probabilities of a 1. y: the truth, 0 or 1.
    class_weights: {0: ..., 1: ...}.
    """
    ...
