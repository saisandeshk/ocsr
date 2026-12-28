import numpy as np


def lle_weights(X: np.ndarray, k: int, reg: float = 1e-3) -> np.ndarray:
    """How each point is mixed from its k nearest neighbors, (N, N),
    with rows that add up to 1. X: (N, D)."""
    N = len(X)
    W = np.zeros((N, N))
    for i in range(N):
        arrows = X - X[i]
        squared = (arrows**2).sum(axis=1)
        squared[i] = np.inf
        near = np.argsort(squared, kind="stable")[:k]
        G = arrows[near] @ arrows[near].T
        w = np.linalg.solve(G + reg * np.trace(G) * np.eye(k), np.ones(k))
        W[i, near] = w / w.sum()
    return W


def lle_embedding(W: np.ndarray, dims: int) -> np.ndarray:
    """Points in few dimensions, (N, dims), that are mixed from each other in nearly
    the same way. W: (N, N)."""
    rest = np.eye(len(W)) - W
    _, vectors = np.linalg.eigh(rest.T @ rest)
    return vectors[:, 1 : dims + 1]
