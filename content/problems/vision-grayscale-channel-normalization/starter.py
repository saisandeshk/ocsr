import numpy as np


def to_grayscale(img: np.ndarray) -> np.ndarray:
    """The brightness of each pixel, (H, W), of a picture with red,
    green and blue, (H, W, 3)."""
    ...


def channel_stats(images: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """The mean and the standard deviation of each color, both (3,),
    over all pixels of all pictures."""
    ...


def normalize_channels(
    img: np.ndarray, mean: np.ndarray, std: np.ndarray
) -> np.ndarray:
    """The picture, (H, W, 3), with each color on the scale of the training pictures."""
    ...
