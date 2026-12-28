import numpy as np


def quantize_rows(W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Whole numbers from -127 to 127, int8 (M, N),
    and one scale for each row of W, (M,)."""
    largest = np.abs(W).max(axis=1)
    scales = np.where(largest > 0, largest / 127, 1.0)
    return np.round(W / scales[:, None]).astype(np.int8), scales


def multiply(
    Q: np.ndarray, scales: np.ndarray, q: np.ndarray, scale: float
) -> np.ndarray:
    """W @ x, (M,), from the whole numbers Q, int8 (M, N), and q, int8 (N,),
    and their scales."""
    return Q.astype(np.int32) @ q.astype(np.int32) * scales * scale
