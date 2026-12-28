import numpy as np


def encode(
    categories: np.ndarray, y: np.ndarray, asked: np.ndarray, m: float
) -> np.ndarray:
    """For each category that is asked, the mean of y over its rows,
    with m average rows added. y: (N,)."""
    middle = y.mean()
    number = {}
    for c in np.unique(categories):
        rows = y[categories == c]
        number[c] = (rows.sum() + m * middle) / (len(rows) + m)
    return np.array([number.get(c, middle) for c in asked], dtype=float)


def encode_training(
    categories: np.ndarray, y: np.ndarray, fold: np.ndarray, m: float
) -> np.ndarray:
    """The number for each training row, (N,),
    learned only from the rows of the other folds. fold: (N,)."""
    out = np.empty(len(y))
    for f in np.unique(fold):
        mine = fold == f
        out[mine] = encode(categories[~mine], y[~mine], categories[mine], m)
    return out
