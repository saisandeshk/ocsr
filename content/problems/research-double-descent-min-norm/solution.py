import numpy as np


def shortest(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """The w with X @ w = y and the smallest length, (d,).

    X: (n, d) with n < d. y: (n,).
    """
    return X.T @ np.linalg.solve(X @ X.T, y)


def descend(
    X: np.ndarray, y: np.ndarray, start: np.ndarray, lr: float, steps: int
) -> np.ndarray:
    """The weights (d,) after so many steps of gradient descent on half the squared
    length of X @ w - y."""
    w = start.copy()
    for _ in range(steps):
        w -= lr * X.T @ (X @ w - y)
    return w


def where_it_ends(X: np.ndarray, y: np.ndarray, start: np.ndarray) -> np.ndarray:
    """The solution at which gradient descent from `start` arrives after
    many steps, (d,)."""
    return start + shortest(X, y - X @ start)
