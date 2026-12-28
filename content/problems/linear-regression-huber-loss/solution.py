import numpy as np


def huber_loss(input: np.ndarray, target: np.ndarray, delta: float = 1.0) -> float:
    """The mean Huber loss of the predictions `input`.

    Both arrays have the same shape.
    """
    miss = np.abs(input - target)
    inside = np.minimum(miss, delta)
    return float((inside * (miss - inside / 2)).mean())


def row_weights(r: np.ndarray, delta: float) -> np.ndarray:
    """How much each row is trusted: 1 for a miss of up to delta, less beyond.

    r: (N,). Returns (N,).
    """
    return delta / np.maximum(np.abs(r), delta)


def huber_fit(X: np.ndarray, y: np.ndarray, delta: float, steps: int) -> np.ndarray:
    """The weights (D,) after so many rounds of weighted least squares.

    X: (N, D). y: (N,).
    """
    w = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(steps):
        root = np.sqrt(row_weights(X @ w - y, delta))
        w = np.linalg.lstsq(root[:, None] * X, root * y, rcond=None)[0]
    return w
