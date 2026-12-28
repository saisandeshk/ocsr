import numpy as np


def perceptron_train(
    X: np.ndarray, y: np.ndarray, rounds: int
) -> tuple[np.ndarray, float, int]:
    """(w, b, mistakes) after at most so many rounds through the rows.

    X: (N, D). y: (N,), -1 or 1.
    """
    w, b, mistakes = np.zeros(X.shape[1]), 0.0, 0
    for _ in range(rounds):
        before = mistakes
        for x, label in zip(X, y):
            if label * (w @ x + b) <= 0:
                w = w + label * x
                b += float(label)
                mistakes += 1
        if mistakes == before:
            break
    return w, b, mistakes


def most_mistakes(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> float:
    """How many mistakes the rule can make at most,
    from any w and b that separate the classes."""
    Z, v = np.column_stack([X, np.ones(len(X))]), np.append(w, b)
    longest = np.linalg.norm(Z, axis=1).max()
    gap = (y * (Z @ v)).min() / np.linalg.norm(v)
    return float((longest / gap) ** 2)
