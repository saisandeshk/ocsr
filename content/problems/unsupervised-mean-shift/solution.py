import numpy as np


def climb(X: np.ndarray, bandwidth: float, steps: int) -> np.ndarray:
    """Where the walkers that start at the points of X, (N, D),
    are after so many steps, (N, D)."""
    walkers = X.astype(float)
    for _ in range(steps):
        squared = ((walkers[:, None] - X) ** 2).sum(axis=2)
        weights = np.exp(-squared / (2 * bandwidth**2))
        walkers = weights @ X / weights.sum(axis=1, keepdims=True)
    return walkers


def mean_shift(X: np.ndarray, bandwidth: float, steps: int = 300) -> np.ndarray:
    """A label for each point, (N,): the hill that its walker has climbed."""
    if bandwidth <= 0:
        raise ValueError("the bandwidth has to be above 0")
    founders, labels = [], []
    for walker in climb(X, bandwidth, steps):
        near = [
            g
            for g, place in enumerate(founders)
            if np.linalg.norm(walker - place) < bandwidth / 2
        ]
        if not near:
            founders.append(walker)
        labels.append(near[0] if near else len(founders) - 1)
    return np.array(labels)
