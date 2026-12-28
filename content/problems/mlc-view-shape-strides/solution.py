import numpy as np
from numpy.lib.stride_tricks import as_strided


def _count(length: int, size: int, step: int) -> int:
    """How many windows fit completely."""
    if size > length:
        raise ValueError(f"a window of {size} does not fit into {length}")
    return (length - size) // step + 1


def windows(x: np.ndarray, size: int, step: int = 1) -> np.ndarray:
    """All windows of this size, as a view on x. x: (N,). Returns (W, size)."""
    (stride,) = x.strides
    return as_strided(x, (_count(len(x), size, step), size), (step * stride, stride))


def windows_2d(image: np.ndarray, size: int, step: int = 1) -> np.ndarray:
    """All square windows of this size, as a view on the image.

    image: (H, W). Returns (R, C, size, size).
    """
    down, right = image.strides
    rows, columns = (_count(length, size, step) for length in image.shape)
    return as_strided(
        image, (rows, columns, size, size), (step * down, step * right, down, right)
    )
