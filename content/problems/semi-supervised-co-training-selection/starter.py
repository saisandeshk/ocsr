import numpy as np


def most_sure(P: np.ndarray, n: int) -> tuple[np.ndarray, np.ndarray]:
    """The numbers of the n rows that are most surely 0,
    and of those that are most surely 1. P: (M, 2)."""
    ...


def co_train(
    A: np.ndarray, B: np.ndarray, y: np.ndarray, rounds: int, n: int
) -> np.ndarray:
    """The labels, (N,), after so many rounds in which two views teach each other.

    y: (N,), 0, 1 or -1.
    """
    ...


# Ready to use:


def sure(X: np.ndarray, y: np.ndarray, X_new: np.ndarray) -> np.ndarray:
    """The probabilities of the classes 0 and 1 for new rows, (M, 2),
    from the centers of the labeled rows."""
    centers = np.array([X[y == k].mean(axis=0) for k in (0, 1)])
    d = ((X_new[:, None] - centers) ** 2).sum(axis=2)
    p = np.exp(-(d - d.min(axis=1, keepdims=True)) / 2)
    return p / p.sum(axis=1, keepdims=True)
