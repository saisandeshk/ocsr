import numpy as np

from _load import load_solution

soft_threshold = load_solution("problem-53-lasso-soft-threshold").soft_threshold


def shrink(z: np.ndarray, lr: float, l1: float, l2: float) -> np.ndarray:
    """The weights after both penalties have pulled at z for a step of the length lr.

    Any shape.
    """
    return soft_threshold(z, lr * l1) / (1 + lr * l2)


def elastic_net(
    X: np.ndarray, y: np.ndarray, l1: float, l2: float, start: np.ndarray, steps: int
) -> np.ndarray:
    """Weights (d,) after so many rounds of a gradient step and a shrinking.

    X: (N, d). y: (N,). start: (d,).
    """
    N = len(X)
    lr = N / np.linalg.norm(X, 2) ** 2
    w = start.copy()
    for _ in range(steps):
        w = shrink(w - lr * X.T @ (X @ w - y) / N, lr, l1, l2)
    return w
