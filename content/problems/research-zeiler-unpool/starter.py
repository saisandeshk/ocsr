import numpy as np


def max_pool(x: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """The largest value of each window of x, (H, W), and its place in the window.

    Both (H / size, W / size).
    """
    ...


def unpool(pooled: np.ndarray, switches: np.ndarray, size: int) -> np.ndarray:
    """Each value of `pooled`, (h, w), at the place that its switch names,
    and 0 elsewhere: (h * size, w * size)."""
    ...
