import numpy as np


def measured(
    X: np.ndarray, Y: np.ndarray, H: int, rng: np.random.Generator
) -> np.ndarray:
    """The mean product of the outputs of H random ReLU units.

    X: (M, D), Y: (N, D). Returns (M, N).
    """
    W = rng.normal(size=(H, X.shape[1]))
    return np.maximum(0, X @ W.T) @ np.maximum(0, Y @ W.T).T / H


def infinite(X: np.ndarray, Y: np.ndarray) -> np.ndarray:
    """What this becomes for infinitely many units.

    X: (M, D), Y: (N, D). Returns (M, N).
    """
    lengths = np.outer(np.linalg.norm(X, axis=1), np.linalg.norm(Y, axis=1))
    cosine = np.clip(X @ Y.T / np.where(lengths > 0, lengths, 1), -1, 1)
    angle = np.arccos(cosine)
    return lengths / (2 * np.pi) * (np.sin(angle) + (np.pi - angle) * cosine)
