import numpy as np


def doubly_stochastic_penalty(alpha: np.ndarray) -> float:
    """The squared distance of the coverage of each place from 1, added up.

    alpha: (T, L), a row for each word.
    """
    return float(((1 - alpha.sum(axis=0)) ** 2).sum())


def penalty_gradient(scores: np.ndarray) -> np.ndarray:
    """The gradient of the penalty for the scores (T, L),
    whose softmax along each row gives the weights. (T, L)."""
    e = np.exp(scores - scores.max(axis=1, keepdims=True))
    alpha = e / e.sum(axis=1, keepdims=True)
    slope = -2 * (1 - alpha.sum(axis=0))
    return alpha * (slope - (alpha @ slope)[:, None])
