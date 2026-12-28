import numpy as np


def sample(img: np.ndarray, y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The values of a picture, (H, W), at the rows y and columns x,
    two arrays of the same shape."""
    ...


def bilinear_resize(img: np.ndarray, out_h: int, out_w: int) -> np.ndarray:
    """The picture, (H, W), in a new size, (out_h, out_w), covering the same area."""
    ...
