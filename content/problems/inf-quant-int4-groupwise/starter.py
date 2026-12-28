import numpy as np


def squeeze(W: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """Two weights per byte, uint8 (M, N / 2),
    and a scale for each group of size weights, (M, N / size). W: (M, N)."""
    ...


def unpack(packed: np.ndarray, scales: np.ndarray) -> np.ndarray:
    """The approximate weights, (M, N)."""
    ...
