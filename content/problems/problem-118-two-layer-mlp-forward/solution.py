import numpy as np


def forward(
    X: np.ndarray, W1: np.ndarray, b1: np.ndarray, W2: np.ndarray, b2: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """The hidden numbers, (N, H), and the outputs, (N, K).

    X: (N, D), W1: (H, D), b1: (H,), W2: (K, H), b2: (K,).
    """
    hidden = np.maximum(0, X @ W1.T + b1)
    return hidden, hidden @ W2.T + b2


def through_points(
    xs: np.ndarray, ys: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """The weights W1, b1, W2, b2 of a network that runs through these points
    in straight lines. xs, ys: (P,)."""
    slopes = np.diff(ys) / np.diff(xs)
    bends = np.diff(slopes, prepend=0)
    return np.ones((len(bends), 1)), -xs[:-1], bends[None, :], ys[:1]
