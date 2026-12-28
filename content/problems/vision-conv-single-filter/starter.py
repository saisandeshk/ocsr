import numpy as np


def conv2d_single_filter(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """The filter at every place where it fits.

    image: (H, W). kernel: (kH, kW). Returns (H - kH + 1, W - kW + 1).
    """
    ...
