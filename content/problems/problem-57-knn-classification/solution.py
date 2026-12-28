import numpy as np


def knn_classify(
    X: np.ndarray, labels: np.ndarray, queries: np.ndarray, k: int
) -> np.ndarray:
    """The class with the most votes among the k closest examples.

    X: (N, d). queries: (Q, d). Returns (Q,).
    """
    squared = ((queries[:, None] - X[None]) ** 2).sum(axis=-1)
    votes = labels[
        np.argsort(squared, axis=1, kind="stable")[:, :k]
    ]  # (Q, k), the closest first
    support = (votes[:, :, None] == votes[:, None, :]).sum(
        axis=-1
    )  # how many of the k say the same
    return votes[np.arange(len(votes)), support.argmax(axis=1)]
