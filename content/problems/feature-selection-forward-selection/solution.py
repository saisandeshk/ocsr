import itertools

import numpy as np


def r_squared(X: np.ndarray, y: np.ndarray) -> float:
    """The share of the variance of y, (N,), that the best linear fit with a constant
    explains. X: (N, D)."""
    A = np.column_stack([np.ones(len(y)), X])
    rest = y - A @ np.linalg.lstsq(A, y, rcond=None)[0]
    return float(1 - rest @ rest / ((y - y.mean()) ** 2).sum())


def _best(sets: list[list[int]], X: np.ndarray, y: np.ndarray) -> list[int]:
    """The first of the sets of columns that no other one beats clearly."""
    winner, most = sets[0], -np.inf
    for columns in sets:
        score = r_squared(X[:, columns], y)
        if score > most + 1e-12:
            winner, most = columns, score
    return winner


def forward_selection(X: np.ndarray, y: np.ndarray, k: int) -> list[int]:
    """The numbers of k columns, each chosen as the best addition to those before it."""
    chosen: list[int] = []
    for _ in range(k):
        chosen = _best(
            [chosen + [j] for j in range(X.shape[1]) if j not in chosen], X, y
        )
    return chosen


def best_subset(X: np.ndarray, y: np.ndarray, k: int) -> list[int]:
    """The best of all sets of k columns, ascending."""
    return _best([list(c) for c in itertools.combinations(range(X.shape[1]), k)], X, y)
