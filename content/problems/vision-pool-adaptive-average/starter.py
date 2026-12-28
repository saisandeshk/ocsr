import numpy as np


def windows(n: int, m: int) -> list[tuple[int, int]]:
    """Start and end of each of m windows that cover n pixels.

    The end is not part of the window.
    """
    ...


def adaptive_avg_pool2d(
    image: np.ndarray, output_size: tuple[int, int] = (1, 1)
) -> np.ndarray:
    """The means of as many windows as are asked for, (C, *output_size).

    image: (C, H, W).
    """
    ...
