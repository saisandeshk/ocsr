import numpy as np
from numpy.lib.stride_tricks import as_strided


def windows(x: np.ndarray, size: int, step: int = 1) -> np.ndarray:
    """All windows of this size, as a view on x. x: (N,). Returns (W, size)."""
    ...


def windows_2d(image: np.ndarray, size: int, step: int = 1) -> np.ndarray:
    """All square windows of this size, as a view on the image.

    image: (H, W). Returns (R, C, size, size).
    """
    ...
