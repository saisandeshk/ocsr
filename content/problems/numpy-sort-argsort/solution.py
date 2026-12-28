import numpy as np


def places(scores: np.ndarray) -> np.ndarray:
    """The place of each score, (N,): 1 for the highest,
    and equal ones share the better place."""
    return 1 + len(scores) - np.searchsorted(np.sort(scores), scores, side="right")


def mean_ranks(x: np.ndarray) -> np.ndarray:
    """The rank of each value, (N,): 1 for the smallest,
    and equal ones share the mean of their ranks."""
    order = np.sort(x)
    below, up_to = (
        np.searchsorted(order, x, side="left"),
        np.searchsorted(order, x, side="right"),
    )
    return (below + 1 + up_to) / 2


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    """How far x and y, (N,), rise together: the correlation of their ranks."""
    a, b = mean_ranks(x), mean_ranks(y)
    a, b = a - a.mean(), b - b.mean()
    return a @ b / np.sqrt((a @ a) * (b @ b))
