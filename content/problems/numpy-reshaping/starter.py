import numpy as np


def to_tiles(image: np.ndarray, size: int) -> np.ndarray:
    """The square tiles of an image, row by row.

    image: (H, W, C). Returns (T, size, size, C).
    """
    ...


def from_tiles(tiles: np.ndarray, height: int, width: int) -> np.ndarray:
    """The image (height, width, C) that these tiles come from.

    tiles: (T, size, size, C).
    """
    ...
