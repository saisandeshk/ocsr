import numpy as np


def horizontal_flip(image: np.ndarray) -> np.ndarray:
    """The image with left and right exchanged.

    image: (height, width, channels) or (height, width).
    """
    ...


def random_crop(
    image: np.ndarray, crop_h: int, crop_w: int, rng: np.random.Generator
) -> np.ndarray:
    """A window at a random place.

    image: (height, width, ...). The result: (crop_h, crop_w, ...).
    """
    ...


def augment(images: np.ndarray, pad: int, rng: np.random.Generator) -> np.ndarray:
    """Every image shifted by up to pad pixels, and mirrored in half of the cases.

    images: (N, height, width, channels). The result has the same shape.
    """
    ...
