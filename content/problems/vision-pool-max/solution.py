import numpy as np


def max_pool2d(
    image: np.ndarray, kernel_size: int, stride: int | None = None
) -> np.ndarray:
    """The largest value of each window, for each map by itself. image: (C, H, W).

    Without a stride, the windows lie side by side.
    """
    stride = kernel_size if stride is None else stride
    maps, height, width = image.shape
    tops, lefts = (
        range(0, length - kernel_size + 1, stride) for length in (height, width)
    )
    out = np.empty((maps, len(tops), len(lefts)), image.dtype)
    for i, top in enumerate(tops):
        for j, left in enumerate(lefts):
            out[:, i, j] = image[
                :, top : top + kernel_size, left : left + kernel_size
            ].max(axis=(1, 2))
    return out
