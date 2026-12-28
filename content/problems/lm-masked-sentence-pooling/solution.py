import numpy as np


def pool_sentence(hidden: np.ndarray, mask: np.ndarray, mode: str) -> np.ndarray:
    """One vector for each sentence.

    hidden: (B, T, d). mask: (B, T), 1 for a real token. Result: (B, d).
    """
    real = mask.astype(bool)[:, :, None]
    lengths = real.sum(axis=1)  # (B, 1)
    if mode == "cls":
        return hidden[:, 0]
    if mode == "mean":
        return np.where(real, hidden, 0).sum(axis=1) / lengths
    if mode == "max":
        return np.where(real, hidden, -np.inf).max(axis=1)
    if mode == "last":
        return hidden[np.arange(len(hidden)), lengths[:, 0] - 1]
    raise ValueError(f"unknown mode: {mode}")
