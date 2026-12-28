import itertools

import numpy as np


def vote_weights(accuracy: np.ndarray) -> np.ndarray:
    """The best weight for each voter, (M,), from how often each is right, (M,)."""
    return np.log(accuracy / (1 - accuracy))


def weighted_vote(answers: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """The class with the largest total weight for each row, (N,).

    answers: (M, N), classes from 0. weights: (M,).
    """
    votes = np.eye(answers.max() + 1)[answers]
    return np.einsum("m,mnk->nk", weights, votes).argmax(axis=1)


def chance_right(accuracy: np.ndarray, weights: np.ndarray) -> float:
    """How often the weighted vote of independent voters is right if there are two
    answers. Both (M,)."""
    total = 0.0
    for pattern in itertools.product((True, False), repeat=len(accuracy)):
        right = np.array(pattern)
        balance = np.where(right, weights, -weights).sum()
        share = 0.5 if abs(balance) <= 1e-9 else float(balance > 0)
        total += share * np.where(right, accuracy, 1 - accuracy).prod()
    return float(total)
