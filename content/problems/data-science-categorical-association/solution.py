import numpy as np


def count_pairs(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """How often each pair of values occurs.

    Rows: the sorted values of a. Columns: those of b. a, b: (N,).
    """
    (rows, i), (columns, j) = (np.unique(x, return_inverse=True) for x in (a, b))
    table = np.zeros((len(rows), len(columns)), dtype=int)
    np.add.at(table, (i, j), 1)
    return table


def cramers_v(a: np.ndarray, b: np.ndarray) -> float:
    """From 0, if the columns are independent, to 1,
    if one of them gives the other away."""
    seen = count_pairs(a, b)
    if min(seen.shape) == 1:
        return 0.0
    expected = np.outer(seen.sum(axis=1), seen.sum(axis=0)) / len(a)
    chi2 = np.sum((seen - expected) ** 2 / expected)
    return float(np.sqrt(chi2 / (len(a) * (min(seen.shape) - 1))))
