import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def sobel_gradients(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The slope of the brightness to the right and downwards, both (H - 2, W - 2),
    for a picture (H, W)."""
    ...


def sobel_edges(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The strength of the slope and its direction in degrees, both (H - 2, W - 2)."""
    ...
