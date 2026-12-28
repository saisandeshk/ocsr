import numpy as np


def choice_scores(given: list, alone: list, how: str) -> np.ndarray:
    """A score for each of the K answers, (K,). how: "sum", "mean" or "gain".

    given, alone: for each answer the log-probabilities of its tokens,
    with and without the question before it.
    """
    total = np.array([np.sum(tokens) for tokens in given])
    if how == "sum":
        return total
    if how == "mean":
        return total / [len(tokens) for tokens in given]
    if how == "gain":
        return total - [np.sum(tokens) for tokens in alone]
    raise ValueError(f"{how!r} is no way to score an answer")


def accuracy(questions: list[tuple[list, list, int]], how: str) -> float:
    """The share of questions whose right answer has the highest score.

    A question: (given, alone, label).
    """
    right = [
        np.argmax(choice_scores(given, alone, how)) == label
        for given, alone, label in questions
    ]
    return float(np.mean(right))
