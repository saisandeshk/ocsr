import numpy as np


def add_frame(image: np.ndarray, width: int, value: float | np.ndarray) -> None:
    """Paints a frame into the image itself. image: (H, W) or (H, W, 3)."""
    ...


def inside(image: np.ndarray, width: int) -> np.ndarray:
    """The part inside of a frame of this width, as a view on the image."""
    ...
