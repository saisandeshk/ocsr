import numpy as np


def conv2d_single_filter(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """The filter at every place where it fits.

    image: (H, W). kernel: (kH, kW). Returns (H - kH + 1, W - kW + 1).
    """
    kH, kW = kernel.shape
    rows, columns = image.shape[0] - kH + 1, image.shape[1] - kW + 1
    out = np.empty((rows, columns), np.result_type(image, kernel))
    for i in range(rows):
        for j in range(columns):
            out[i, j] = np.sum(image[i : i + kH, j : j + kW] * kernel)
    return out
