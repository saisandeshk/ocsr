import numpy as np


def brighten(image: np.ndarray, amount: int) -> np.ndarray:
    """The image with amount added to every pixel, kept within 0 to 255.

    image, result: uint8 of any shape.
    """
    ...


def difference(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """How far two images lie apart in each pixel.

    a, b, result: uint8 of the same shape.
    """
    ...
