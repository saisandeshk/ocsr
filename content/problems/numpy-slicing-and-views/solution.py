import numpy as np


def add_frame(image: np.ndarray, width: int, value: float | np.ndarray) -> None:
    """Paints a frame into the image itself. image: (H, W) or (H, W, 3)."""
    # Counted from the front: a width of 0 would turn -width: into everything.
    bottom, right = (max(length - width, 0) for length in image.shape[:2])
    image[:width] = value
    image[bottom:] = value
    image[:, :width] = value
    image[:, right:] = value


def inside(image: np.ndarray, width: int) -> np.ndarray:
    """The part inside of a frame of this width, as a view on the image."""
    bottom, right = (max(length - width, 0) for length in image.shape[:2])
    return image[width:bottom, width:right]
