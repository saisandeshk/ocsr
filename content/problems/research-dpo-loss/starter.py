import math

import numpy as np


def careful_loss(margins: np.ndarray, eps: float) -> float:
    """The mean loss of pairs with these margins, (N,),
    if each vote is wrong with the probability eps."""
    ...


def careful_gradient(margins: np.ndarray, eps: float) -> np.ndarray:
    """The derivative of the mean loss with respect to each margin, (N,)."""
    ...


def content_at(eps: float) -> float:
    """The margin at which the loss of a pair is smallest."""
    ...
