import numpy as np


def pointwise_conv(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """New maps from the old ones at each pixel, (C_out, H, W).

    x: (C_in, H, W). kernel: (C_out, C_in, 1, 1).
    """
    pixels = x.reshape(len(x), -1)
    return (kernel[:, :, 0, 0] @ pixels).reshape(len(kernel), *x.shape[1:])
