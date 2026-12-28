import numpy as np


def to_tiles(image: np.ndarray, size: int) -> np.ndarray:
    """The square tiles of an image, row by row.

    image: (H, W, C). Returns (T, size, size, C).
    """
    height, width, colors = image.shape
    if height % size or width % size:
        raise ValueError(
            f"tiles of {size} do not fit into an image of {height} by {width}"
        )
    split = image.reshape(height // size, size, width // size, size, colors)
    return split.transpose(0, 2, 1, 3, 4).reshape(-1, size, size, colors)


def from_tiles(tiles: np.ndarray, height: int, width: int) -> np.ndarray:
    """The image (height, width, C) that these tiles come from.

    tiles: (T, size, size, C).
    """
    size, colors = tiles.shape[2:]
    split = tiles.reshape(height // size, width // size, size, size, colors)
    return split.transpose(0, 2, 1, 3, 4).reshape(height, width, colors)
