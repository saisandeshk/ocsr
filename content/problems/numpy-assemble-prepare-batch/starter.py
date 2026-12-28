import numpy as np


def to_batch(images: list[np.ndarray], mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """N pictures (H, W, 3) of uint8 as one float32 array (N, 3, H, W),
    scaled per color. mean, std: (3,)."""
    ...


def to_images(batch: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """The pictures of a batch (N, 3, H, W) as uint8, (N, H, W, 3). mean, std: (3,)."""
    ...
