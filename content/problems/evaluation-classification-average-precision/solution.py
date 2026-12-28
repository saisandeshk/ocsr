import numpy as np


def average_precision(y_true: np.ndarray, scores: np.ndarray) -> float:
    """The mean of the precision at each positive example, from the highest score down.

    y_true: (N,), 0 or 1. scores: (N,).
    """
    y_true, scores = np.asarray(y_true), np.asarray(scores)
    if y_true.shape != scores.shape:
        raise ValueError(f"There are {y_true.size} labels and {scores.size} scores.")
    if not (y_true == 1).any():
        raise ValueError("There is not a single positive example.")
    order = np.argsort(-scores)
    found, falling = np.cumsum(y_true[order] == 1), scores[order]
    last = np.append(
        np.flatnonzero(np.diff(falling)), len(falling) - 1
    )  # of each run of equal scores
    precision = found[last] / (last + 1)
    return float(np.sum(precision * np.diff(found[last], prepend=0)) / found[-1])
