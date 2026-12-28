import numpy as np

from _load import load_solution

svm_objective = load_solution("problem-55-linear-svm-hinge-loss").svm_objective


def svm_subgradient(
    X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, reg: float
) -> tuple[np.ndarray, float]:
    """The slopes of the objective for w, (d,), and b.

    An example with a margin of exactly 1 does not count.
    """
    pull = y * (y * (X @ w + b) < 1)
    return reg * w - pull @ X / len(X), float((-pull).mean())


def train_svm(
    X: np.ndarray, y: np.ndarray, reg: float, lr: float, steps: int
) -> tuple[np.ndarray, float]:
    """The best (w, b) on the way of so many steps from 0.

    X: (N, d). y: (N,), -1 or 1.
    """
    w, b = np.zeros(X.shape[1]), 0.0
    best, lowest = (w, b), svm_objective(X, y, w, b, reg)
    for _ in range(steps):
        slope_w, slope_b = svm_subgradient(X, y, w, b, reg)
        w, b = w - lr * slope_w, b - lr * slope_b
        loss = svm_objective(X, y, w, b, reg)
        if loss < lowest:
            best, lowest = (w, b), loss
    return best
