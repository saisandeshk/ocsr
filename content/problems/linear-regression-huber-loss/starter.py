import numpy as np


def huber_loss(input: np.ndarray, target: np.ndarray, delta: float = 1.0) -> float:
    """The mean Huber loss of the predictions `input`.

    Both arrays have the same shape.
    """
    ...


def row_weights(r: np.ndarray, delta: float) -> np.ndarray:
    """How much each row is trusted: 1 for a miss of up to delta, less beyond.

    r: (N,). Returns (N,).
    """
    ...


def huber_fit(X: np.ndarray, y: np.ndarray, delta: float, steps: int) -> np.ndarray:
    """The weights (D,) after so many rounds of weighted least squares.

    X: (N, D). y: (N,).
    """
    ...
