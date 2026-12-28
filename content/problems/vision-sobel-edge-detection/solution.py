import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def sobel_gradients(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The slope of the brightness to the right and downwards, both (H - 2, W - 2),
    for a picture (H, W)."""
    K_x = np.outer([1.0, 2.0, 1.0], [-1.0, 0.0, 1.0])
    return conv2d_single_filter(img, K_x), conv2d_single_filter(img, K_x.T)


def sobel_edges(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """The strength of the slope and its direction in degrees, both (H - 2, W - 2)."""
    g_x, g_y = sobel_gradients(img)
    return np.hypot(g_x, g_y), np.degrees(np.arctan2(g_y, g_x))
