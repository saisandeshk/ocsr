import numpy as np


def bce_loss(p: np.ndarray, y: np.ndarray) -> float:
    """The mean of -ln(the probability of what happened).

    p: the predicted probabilities of a 1. y: what happened, 0 or 1, in the same shape.
    """
    ...
