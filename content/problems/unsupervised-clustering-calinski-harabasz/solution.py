import numpy as np


def _groups(
    X: np.ndarray, labels: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(group of each point, sizes, centers), with the groups numbered from 0."""
    names, group, sizes = np.unique(labels, return_inverse=True, return_counts=True)
    if not 2 <= len(names) < len(X):
        raise ValueError(
            "there have to be at least 2 groups, and fewer groups than points"
        )
    return (
        group,
        sizes,
        np.array([X[group == k].mean(axis=0) for k in range(len(names))]),
    )


def calinski_harabasz(X: np.ndarray, labels: np.ndarray) -> float:
    """The scatter between the groups over that inside them.

    Larger is better. X: (N, D). labels: (N,).
    """
    group, sizes, centers = _groups(X, labels)
    between = (sizes * ((centers - X.mean(axis=0)) ** 2).sum(axis=1)).sum() / (
        len(sizes) - 1
    )
    inside = ((X - centers[group]) ** 2).sum() / (len(X) - len(sizes))
    return float(between / inside) if inside > 0 else float("inf")


def davies_bouldin(X: np.ndarray, labels: np.ndarray) -> float:
    """How close each group is to its worst neighbor, on average. Smaller is better."""
    group, sizes, centers = _groups(X, labels)
    width = np.bincount(group, np.linalg.norm(X - centers[group], axis=1)) / sizes
    apart = np.linalg.norm(centers[:, None] - centers, axis=2)
    np.fill_diagonal(apart, np.inf)
    return float(((width[:, None] + width) / apart).max(axis=1).mean())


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
