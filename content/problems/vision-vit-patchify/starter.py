import numpy as np


def patchify(image: np.ndarray, p: int) -> np.ndarray:
    """The squares of p by p pixels of an image (C, H, W),
    one in each row: (N, C * p * p)."""
    ...


def unpatchify(patches: np.ndarray, p: int, height: int) -> np.ndarray:
    """The image (C, height, W) that consists of these patches (N, C * p * p)."""
    ...
