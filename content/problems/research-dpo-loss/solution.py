import math

import numpy as np


def careful_loss(margins: np.ndarray, eps: float) -> float:
    """The mean loss of pairs with these margins, (N,),
    if each vote is wrong with the probability eps."""
    return float(
        np.mean((1 - eps) * np.logaddexp(0, -margins) + eps * np.logaddexp(0, margins))
    )


def careful_gradient(margins: np.ndarray, eps: float) -> np.ndarray:
    """The derivative of the mean loss with respect to each margin, (N,)."""
    believes = np.exp(-np.logaddexp(0, -margins))
    return (believes - (1 - eps)) / len(margins)


def content_at(eps: float) -> float:
    """The margin at which the loss of a pair is smallest."""
    return math.log((1 - eps) / eps) if eps > 0 else math.inf
