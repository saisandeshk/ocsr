import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter


def conv2d_multi_channel(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """One filter over all layers of an image. image: (C, H, W). kernel: (C, kH, kW).

    Returns (H - kH + 1, W - kW + 1).
    """
    ...
