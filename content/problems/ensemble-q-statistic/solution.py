import numpy as np


def disagreement(correct: np.ndarray) -> np.ndarray:
    """For each two models, the share of the cases in which only one is right, (M, M).

    correct: (M, N) of bool.
    """
    right, wrong = correct.astype(int), 1 - correct.astype(int)
    return (right @ wrong.T + wrong @ right.T) / correct.shape[1]


def q_statistic(correct: np.ndarray) -> np.ndarray:
    """Q for each two models, (M, M), and nan where it has no value.

    correct: (M, N) of bool.
    """
    right, wrong = correct.astype(int), 1 - correct.astype(int)
    same = (right @ right.T) * (wrong @ wrong.T)
    apart = (right @ wrong.T) * (wrong @ right.T)
    total = same + apart
    return np.divide(
        same - apart, total, out=np.full(total.shape, np.nan), where=total != 0
    )


def majority_right(correct: np.ndarray) -> float:
    """The share of the cases in which more than half of the models are right.

    correct: (M, N) of bool.
    """
    return float((correct.mean(axis=0) > 0.5).mean())
