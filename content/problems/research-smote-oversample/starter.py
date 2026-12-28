import numpy as np


def neighbors(X: np.ndarray, k: int) -> np.ndarray:
    """The row numbers of the k closest other points for each point
    of X, (M, D): (M, k)."""
    ...


def smote(X: np.ndarray, n: int, k: int, rng: np.random.Generator) -> np.ndarray:
    """n new points, (n, D), each on the line between a point of X, (M, D),
    and one of its k nearest neighbors."""
    ...


# Ready to use:
def found(X: np.ndarray, y: np.ndarray, new_X: np.ndarray, new_y: np.ndarray) -> float:
    """The share of the rare ones (label 1) of new_X that have a rare
    one as their nearest neighbor in X."""
    rare = new_X[new_y == 1]
    nearest = np.array([np.sum((X - x) ** 2, axis=1).argmin() for x in rare])
    return float(y[nearest].mean())
