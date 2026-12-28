import numpy as np


def project(X: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    """k random mixtures of the columns of X, (N, D), that nearly keep all distances.

    Returns (N, k).
    """
    if k < 1:
        raise ValueError("k has to be at least 1")
    return X @ (rng.normal(size=(X.shape[1], k)) / np.sqrt(k))


def pair_distances(X: np.ndarray) -> np.ndarray:
    """The distances between all pairs of rows, each pair once."""
    X = X - X.mean(axis=0)
    G = X @ X.T
    i, j = np.triu_indices(len(X), k=1)
    return np.sqrt(np.maximum(0, G[i, i] + G[j, j] - 2 * G[i, j]))


def stretch(X: np.ndarray, Y: np.ndarray) -> tuple[float, float]:
    """The smallest and the largest quotient of a distance in Y, (N, k),
    and the same one in X, (N, D)."""
    quotients = pair_distances(Y) / pair_distances(X)
    return float(quotients.min()), float(quotients.max())
