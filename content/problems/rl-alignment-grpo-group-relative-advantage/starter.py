import numpy as np


def chance_to_learn(p: np.ndarray, G: int) -> np.ndarray:
    """The probability that G answers are neither all right nor all wrong.

    p: that of one right answer, any shape.
    """
    ...


def choose_questions(
    right: np.ndarray, tried: np.ndarray, G: int, count: int
) -> np.ndarray:
    """The numbers of the questions with the highest chance to learn,
    the best one first, (count,).

    right, tried: (Q,), how often each question was answered correctly,
    and how often at all.
    """
    ...
