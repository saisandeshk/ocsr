import numpy as np


def chance_to_learn(p: np.ndarray, G: int) -> np.ndarray:
    """The probability that G answers are neither all right nor all wrong.

    p: that of one right answer, any shape.
    """
    if G == 1:
        return np.zeros_like(p, dtype=float)
    return 1 - p**G - (1 - p) ** G


def choose_questions(
    right: np.ndarray, tried: np.ndarray, G: int, count: int
) -> np.ndarray:
    """The numbers of the questions with the highest chance to learn,
    the best one first, (count,).

    right, tried: (Q,), how often each question was answered correctly,
    and how often at all.
    """
    chances = chance_to_learn((right + 1) / (tried + 2), G)
    return np.argsort(-chances.round(12), kind="stable")[:count]
