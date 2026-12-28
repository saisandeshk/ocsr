import itertools

import numpy as np


def vote_weights(accuracy: np.ndarray) -> np.ndarray:
    """The best weight for each voter, (M,), from how often each is right, (M,)."""
    ...


def weighted_vote(answers: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """The class with the largest total weight for each row, (N,).

    answers: (M, N), classes from 0. weights: (M,).
    """
    ...


def chance_right(accuracy: np.ndarray, weights: np.ndarray) -> float:
    """How often the weighted vote of independent voters is right if there are two
    answers. Both (M,)."""
    ...
