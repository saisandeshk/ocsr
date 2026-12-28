import numpy as np


def calinski_harabasz(X: np.ndarray, labels: np.ndarray) -> float:
    """The scatter between the groups over that inside them.

    Larger is better. X: (N, D). labels: (N,).
    """
    ...


def davies_bouldin(X: np.ndarray, labels: np.ndarray) -> float:
    """How close each group is to its worst neighbor, on average. Smaller is better."""
    ...


# Ready to use:


def k_means(X: np.ndarray, k: int) -> np.ndarray:
    """Labels from 0 to k - 1.

    Each first center is the point farthest from those before it.
    """
    centers = X[:1]
    for _ in range(k - 1):
        nearest = np.linalg.norm(X[:, None] - centers, axis=2).min(axis=1)
        centers = np.vstack([centers, X[nearest.argmax()]])
    for _ in range(100):
        labels = np.linalg.norm(X[:, None] - centers, axis=2).argmin(axis=1)
        centers = np.array(
            [
                X[labels == j].mean(axis=0) if (labels == j).any() else centers[j]
                for j in range(k)
            ]
        )
    return labels
