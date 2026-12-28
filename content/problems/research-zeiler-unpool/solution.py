import numpy as np


def max_pool(x: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """The largest value of each window of x, (H, W), and its place in the window.

    Both (H / size, W / size).
    """
    H, W = x.shape
    windows = (
        x.reshape(H // size, size, W // size, size)
        .swapaxes(1, 2)
        .reshape(H // size, W // size, -1)
    )
    return windows.max(axis=2), windows.argmax(axis=2)


def unpool(pooled: np.ndarray, switches: np.ndarray, size: int) -> np.ndarray:
    """Each value of `pooled`, (h, w), at the place that its switch names,
    and 0 elsewhere: (h * size, w * size)."""
    h, w = pooled.shape
    i, j = np.indices((h, w))
    out = np.zeros((h * size, w * size), pooled.dtype)
    out[i * size + switches // size, j * size + switches % size] = pooled
    return out
