import numpy as np


def kmeans_plus_plus_init(X: np.ndarray, k: int, seed: int = 0) -> np.ndarray:
    """k rows of X that lie well apart, chosen one after the other.

    X: (N, D). Returns (k, D).
    """
    X = np.asarray(X, dtype=float)
    if not 1 <= k <= len(X):
        raise ValueError(f"k is {k}, and there are {len(X)} points.")
    rng = np.random.default_rng(seed)
    chosen = [rng.integers(len(X))]
    nearest = np.full(
        len(X), np.inf
    )  # the squared distance to the nearest center so far
    while len(chosen) < k:
        nearest = np.minimum(nearest, ((X - X[chosen[-1]]) ** 2).sum(axis=1))
        total = nearest.sum()
        chosen.append(
            rng.choice(len(X), p=nearest / total) if total > 0 else rng.integers(len(X))
        )
    return X[chosen]
