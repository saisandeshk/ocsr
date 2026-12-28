import numpy as np


def conv2d_with_stride(
    image: np.ndarray, kernel: np.ndarray, stride: int = 1
) -> np.ndarray:
    """The filter at every stride-th place, down and to the right.

    image: (H, W). kernel: (kH, kW).
    """
    kH, kW = kernel.shape
    tops = range(0, image.shape[0] - kH + 1, stride)
    lefts = range(0, image.shape[1] - kW + 1, stride)
    out = np.empty((len(tops), len(lefts)), np.result_type(image, kernel))
    for i, top in enumerate(tops):
        for j, left in enumerate(lefts):
            out[i, j] = np.sum(image[top : top + kH, left : left + kW] * kernel)
    return out
