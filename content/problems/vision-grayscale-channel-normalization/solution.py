import numpy as np


def to_grayscale(img: np.ndarray) -> np.ndarray:
    """The brightness of each pixel, (H, W), of a picture with red,
    green and blue, (H, W, 3)."""
    return img @ np.array([0.299, 0.587, 0.114])


def channel_stats(images: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray]:
    """The mean and the standard deviation of each color, both (3,),
    over all pixels of all pictures."""
    count, total, squares = 0, np.zeros(3), np.zeros(3)
    for img in images:
        pixels = img.reshape(-1, 3).astype(float)
        count += len(pixels)
        total += pixels.sum(axis=0)
        squares += (pixels**2).sum(axis=0)
    mean = total / count
    return mean, np.sqrt(squares / count - mean**2)


def normalize_channels(
    img: np.ndarray, mean: np.ndarray, std: np.ndarray
) -> np.ndarray:
    """The picture, (H, W, 3), with each color on the scale of the training pictures."""
    return (img - mean) / std
