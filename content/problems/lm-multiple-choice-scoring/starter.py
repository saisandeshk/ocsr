import numpy as np


def choice_scores(given: list, alone: list, how: str) -> np.ndarray:
    """A score for each of the K answers, (K,). how: "sum", "mean" or "gain".

    given, alone: for each answer the log-probabilities of its tokens,
    with and without the question before it.
    """
    ...


def accuracy(questions: list[tuple[list, list, int]], how: str) -> float:
    """The share of questions whose right answer has the highest score.

    A question: (given, alone, label).
    """
    ...
