import numpy as np


def to_batch(images: list[np.ndarray], mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """N pictures (H, W, 3) of uint8 as one float32 array (N, 3, H, W),
    scaled per color. mean, std: (3,)."""
    scaled = (np.stack(images) / 255 - mean) / std
    return scaled.transpose(0, 3, 1, 2).astype(np.float32)


def to_images(batch: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    """The pictures of a batch (N, 3, H, W) as uint8, (N, H, W, 3). mean, std: (3,)."""
    pixels = (batch.transpose(0, 2, 3, 1) * std + mean) * 255
    return np.clip(np.round(pixels), 0, 255).astype(np.uint8)
