import numpy as np


def rotate_forward(img: np.ndarray, angle_deg: float) -> np.ndarray:
    """The picture, (H, W), turned counterclockwise by putting each pixel
    where it lands."""
    ...


def rotate_nearest(img: np.ndarray, angle_deg: float) -> np.ndarray:
    """The picture, (H, W), turned counterclockwise by asking each new
    place where it was."""
    ...
