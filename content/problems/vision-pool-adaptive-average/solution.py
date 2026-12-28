import numpy as np


def windows(n: int, m: int) -> list[tuple[int, int]]:
    """Start and end of each of m windows that cover n pixels.

    The end is not part of the window.
    """
    return [(i * n // m, -(-(i + 1) * n // m)) for i in range(m)]


def adaptive_avg_pool2d(
    image: np.ndarray, output_size: tuple[int, int] = (1, 1)
) -> np.ndarray:
    """The means of as many windows as are asked for, (C, *output_size).

    image: (C, H, W).
    """
    C, H, W = image.shape
    out = np.empty((C, *output_size))
    for i, (top, bottom) in enumerate(windows(H, output_size[0])):
        for j, (left, right) in enumerate(windows(W, output_size[1])):
            out[:, i, j] = image[:, top:bottom, left:right].mean(axis=(1, 2))
    return out
