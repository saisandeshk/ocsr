import numpy as np


def seeded_kmeans(
    X: np.ndarray, seeds: np.ndarray, rounds: int = 100, keep: bool = True
) -> tuple[np.ndarray, np.ndarray]:
    """(labels, centers) with the shapes (N,) and (K, D).

    X: (N, D). seeds: (N,), a group, or -1 for unmarked.
    """
    K = seeds.max() + 1
    if K < 1 or len(np.unique(seeds[seeds >= 0])) < K:
        raise ValueError("every group needs a seed")
    fixed = (seeds >= 0) & keep

    def assign() -> np.ndarray:
        nearest = ((X[:, None] - centers) ** 2).sum(axis=2).argmin(axis=1)
        return np.where(fixed, seeds, nearest)

    centers = np.array([X[seeds == k].mean(axis=0) for k in range(K)])
    labels = assign()
    for _ in range(rounds):
        centers = np.array(
            [
                X[labels == k].mean(axis=0) if (labels == k).any() else centers[k]
                for k in range(K)
            ]
        )
        before, labels = labels, assign()
        if np.array_equal(labels, before):
            break
    return labels, centers
