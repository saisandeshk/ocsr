import numpy as np


def perceptron_train(
    X: np.ndarray, y: np.ndarray, rounds: int
) -> tuple[np.ndarray, float, int]:
    """(w, b, mistakes) after at most so many rounds through the rows.

    X: (N, D). y: (N,), -1 or 1.
    """
    ...


def most_mistakes(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float) -> float:
    """How many mistakes the rule can make at most,
    from any w and b that separate the classes."""
    ...
