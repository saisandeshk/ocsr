import numpy as np


def relief_weights(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """How much more each column differs in the closest stranger than in the closest
    friend, (D,). X: (N, D), y: (N,)."""
    low, spread = X.min(axis=0), np.ptp(X, axis=0)
    Z = (X - low) / np.where(spread > 0, spread, 1)
    total = np.zeros(X.shape[1])
    for i in range(len(Z)):
        apart = np.abs(Z - Z[i])
        distances = apart.sum(axis=1)
        friends = y == y[i]
        strangers = ~friends
        friends[i] = False
        if friends.any() and strangers.any():
            hit = np.where(friends, distances, np.inf).argmin()
            miss = np.where(strangers, distances, np.inf).argmin()
            total += apart[miss] - apart[hit]
    return total / len(X)
