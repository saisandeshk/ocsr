import numpy as np


def equalize_histogram(img: np.ndarray) -> np.ndarray:
    """The gray picture, (H, W) of uint8, with its brightness spread over
    the whole scale."""
    c = np.cumsum(np.bincount(img.ravel(), minlength=256))
    c_0 = c[img.min()]
    if c_0 == img.size:
        return img.copy()
    table = np.round(255 * (c - c_0) / (img.size - c_0))
    return table.clip(0, 255).astype(np.uint8)[img]
