import numpy as np


def leaf_numbers(X: np.ndarray, splits: list[tuple[int, float]]) -> np.ndarray:
    """The number of the leaf for each row of X, (N, D):
    the answers to all splits as a binary number, (N,)."""
    ...


def fit(
    X: np.ndarray, y: np.ndarray, depth: int
) -> tuple[list[tuple[int, float]], np.ndarray]:
    """An oblivious tree for y, (N,): one split for each level,
    and the values of its leaves, (2 ** depth,)."""
    ...
