import numpy as np


def disagreement(correct: np.ndarray) -> np.ndarray:
    """For each two models, the share of the cases in which only one is right, (M, M).

    correct: (M, N) of bool.
    """
    ...


def q_statistic(correct: np.ndarray) -> np.ndarray:
    """Q for each two models, (M, M), and nan where it has no value.

    correct: (M, N) of bool.
    """
    ...


def majority_right(correct: np.ndarray) -> float:
    """The share of the cases in which more than half of the models are right.

    correct: (M, N) of bool.
    """
    ...
