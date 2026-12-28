import numpy as np


def hidden(X: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    """The values of all units and a last column of ones, (N, H + 1).

    X: (N, D). W: (H, D). b: (H,).
    """
    return np.column_stack([np.maximum(0, X @ W.T + b), np.ones(len(X))])


def fit(
    X: np.ndarray, y: np.ndarray, H: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """W (H, D) and b (H,), drawn at random, and the best last layer c (H + 1,)
    for them. X: (N, D). y: (N,)."""
    D = X.shape[1]
    W = rng.normal(size=(H, D))
    W = W / np.linalg.norm(W, axis=1, keepdims=True)
    b = rng.uniform(-1, 1, size=H) * np.sqrt(D)
    c = np.linalg.lstsq(hidden(X, W, b), y, rcond=None)[0]
    return W, b, c


def predict(
    X: np.ndarray, network: tuple[np.ndarray, np.ndarray, np.ndarray]
) -> np.ndarray:
    """The outputs (N,) of a network (W, b, c) for the inputs X (N, D)."""
    W, b, c = network
    return hidden(X, W, b) @ c
