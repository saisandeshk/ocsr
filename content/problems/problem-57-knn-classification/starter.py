import numpy as np


def knn_classify(
    X: np.ndarray, labels: np.ndarray, queries: np.ndarray, k: int
) -> np.ndarray:
    """The class with the most votes among the k closest examples.

    X: (N, d). queries: (Q, d). Returns (Q,).
    """
    ...
