import numpy as np


def threads(X: np.ndarray, width: float) -> np.ndarray:
    """How strongly each two points are tied together, (N, N),
    with zeros on the diagonal. X: (N, D)."""
    ...


def coordinates(W: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """New coordinates of length 1 for each point, (N, k),
    and the k smallest eigenvalues of the Laplacian, (k,)."""
    ...


def spectral_clustering(X: np.ndarray, k: int, width: float) -> np.ndarray:
    """A label from 0 to k - 1 for each point, (N,)."""
    ...


# Ready to use:


def k_means(Z: np.ndarray, k: int) -> np.ndarray:
    """Labels from 0 to k - 1.

    Each first center is the point farthest from those before it.
    """
    centers = Z[:1]
    for _ in range(k - 1):
        nearest = np.linalg.norm(Z[:, None] - centers, axis=2).min(axis=1)
        centers = np.vstack([centers, Z[nearest.argmax()]])
    for _ in range(100):
        labels = np.linalg.norm(Z[:, None] - centers, axis=2).argmin(axis=1)
        centers = np.array(
            [
                Z[labels == j].mean(axis=0) if (labels == j).any() else centers[j]
                for j in range(k)
            ]
        )
    return labels
