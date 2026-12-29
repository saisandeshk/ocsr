from collections.abc import Sequence

import numpy as np


def collapse(path: Sequence[int]) -> tuple[int, ...]:
    """returns: the text of a path: runs become one symbol, and blanks (0) go"""
    ...


def ctc_loss(scores: np.ndarray, text: Sequence[int]) -> tuple[float, np.ndarray]:
    """
    scores: shape (T, C), before the softmax. Symbol 0 is the blank
    returns: minus the logarithm of the probability of text, and the gradient at scores
    """
    ...


def read(scores: np.ndarray, width: int) -> tuple[int, ...]:
    """returns: the most probable text, by a search that keeps width beginnings"""
    ...
