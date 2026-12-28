import numpy as np


def gaussian_kernel(size: int, sigma: float) -> np.ndarray:
    """The weights of a bell curve, (size,), with the sum 1. size is odd."""
    ...


def gaussian_blur(img: np.ndarray, size: int, sigma: float) -> np.ndarray:
    """The picture, (H, W), blurred along its rows and then along its columns."""
    ...
