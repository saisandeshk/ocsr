import numpy as np


def auc_rank(scores: np.ndarray, labels: np.ndarray) -> float:
    """How often a random positive example has a higher score than a random negative
    one. Equal scores count one half.

    scores: (N,). labels: (N,), 0 or 1.
    """
    scores, labels = np.asarray(scores), np.asarray(labels)
    if scores.shape != labels.shape:
        raise ValueError(f"There are {scores.size} scores and {labels.size} labels.")
    if not np.isin(labels, (0, 1)).all():
        raise ValueError("The labels must be 0 or 1.")
    positives = int(labels.sum())
    negatives = len(labels) - positives
    if not positives or not negatives:
        raise ValueError("Both classes are needed.")
    _, group, size = np.unique(scores, return_inverse=True, return_counts=True)
    ranks = (np.cumsum(size) - (size - 1) / 2)[
        group
    ]  # the mean place of each group of equal scores
    return float(
        (ranks[labels == 1].sum() - positives * (positives + 1) / 2)
        / (positives * negatives)
    )
