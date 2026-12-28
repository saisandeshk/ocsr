import numpy as np


def leaf_numbers(X: np.ndarray, splits: list[tuple[int, float]]) -> np.ndarray:
    """The number of the leaf for each row of X, (N, D):
    the answers to all splits as a binary number, (N,)."""
    leaves = np.zeros(len(X), dtype=int)
    for level, (feature, threshold) in enumerate(splits):
        leaves += (X[:, feature] > threshold) * 2**level
    return leaves


def fit(
    X: np.ndarray, y: np.ndarray, depth: int
) -> tuple[list[tuple[int, float]], np.ndarray]:
    """An oblivious tree for y, (N,): one split for each level,
    and the values of its leaves, (2 ** depth,)."""
    splits, leaves, hair = [], np.zeros(len(X), dtype=int), 1e-9 * (y @ y)
    for level in range(depth):
        best = (-np.inf, 0, 0.0)
        for feature in range(X.shape[1]):
            there = np.unique(X[:, feature])
            for threshold in (there[1:] + there[:-1]) / 2:
                gain = _gain(leaves + (X[:, feature] > threshold) * 2**level, y)
                if gain > best[0] + hair:
                    best = (gain, feature, float(threshold))
        splits.append(best[1:])
        leaves = leaf_numbers(X, splits)
    total = np.bincount(leaves, weights=y, minlength=2**depth)
    return splits, total / np.maximum(np.bincount(leaves, minlength=2**depth), 1)


def _gain(leaves: np.ndarray, y: np.ndarray) -> float:
    count = np.bincount(leaves)
    return float(np.sum(np.bincount(leaves, weights=y) ** 2 / np.maximum(count, 1)))
