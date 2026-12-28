import numpy as np


def memberships(X: np.ndarray, centers: np.ndarray, m: float = 2.0) -> np.ndarray:
    """How much each point belongs to each group, (N, K), with rows that add up to 1.

    X: (N, D). centers: (K, D).
    """
    if m <= 1:
        raise ValueError("m has to be above 1")
    d = ((X[:, None] - centers) ** 2).sum(axis=2)
    nearest = d.min(axis=1, keepdims=True)
    on_center = nearest == 0
    # The nearest center has 1 and all others less, so no power can overflow.
    closeness = (nearest / np.where(d > 0, d, 1)) ** (1 / (m - 1))
    u = np.where(on_center, d == 0, closeness)
    return u / u.sum(axis=1, keepdims=True)


def fuzzy_c_means(
    X: np.ndarray, centers: np.ndarray, m: float = 2.0, rounds: int = 100
) -> tuple[np.ndarray, np.ndarray]:
    """(centers, memberships) with the shapes (K, D) and (N, K) after so many rounds."""
    u = memberships(X, centers, m)
    for _ in range(rounds):
        weights = u**m
        centers = weights.T @ X / weights.sum(axis=0)[:, None]
        u = memberships(X, centers, m)
    return centers, u
