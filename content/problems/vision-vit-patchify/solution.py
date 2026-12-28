import numpy as np


def patchify(image: np.ndarray, p: int) -> np.ndarray:
    """The squares of p by p pixels of an image (C, H, W),
    one in each row: (N, C * p * p)."""
    C, H, W = image.shape
    grid = image.reshape(C, H // p, p, W // p, p)
    return grid.transpose(1, 3, 0, 2, 4).reshape(-1, C * p * p)


def unpatchify(patches: np.ndarray, p: int, height: int) -> np.ndarray:
    """The image (C, height, W) that consists of these patches (N, C * p * p)."""
    C, rows = patches.shape[1] // p**2, height // p
    grid = patches.reshape(rows, -1, C, p, p)
    return grid.transpose(2, 0, 3, 1, 4).reshape(C, height, -1)
