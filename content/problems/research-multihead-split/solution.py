import numpy as np


def split_heads(x: np.ndarray, h: int) -> np.ndarray:
    """Gives every head its group of neighboring numbers. (T, d) -> (h, T, d / h)."""
    T, d = x.shape
    return x.reshape(T, h, d // h).transpose(1, 0, 2)


def join_projections(parts: list[np.ndarray]) -> np.ndarray:
    """One matrix (d, d) that does for all heads what their own matrices, (d, d / h)
    each, do one by one."""
    return np.concatenate(parts, axis=1)
