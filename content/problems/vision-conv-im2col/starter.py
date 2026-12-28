import numpy as np


def conv2d_im2col(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Every filter at every place, as one matrix product. image: (C_in, H, W).
    kernel: (C_out, C_in, kH, kW).

    Returns (C_out, H - kH + 1, W - kW + 1).
    """
    ...
