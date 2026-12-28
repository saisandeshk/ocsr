import numpy as np


def hidden(X: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The values of all units and a last column of ones, (N, H + 1).

    X: (N, D). W: (H, D). b: (H,).
    """
    ...


def fit(
    X: np.ndarray, y: np.ndarray, H: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """W (H, D) and b (H,), drawn at random, and the best last layer c (H + 1,)
    for them. X: (N, D). y: (N,)."""
    ...


def predict(
    X: np.ndarray, network: tuple[np.ndarray, np.ndarray, np.ndarray]
) -> np.ndarray:
    """The outputs (N,) of a network (W, b, c) for the inputs X (N, D)."""
    ...
