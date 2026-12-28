import numpy as np


def max_pool2d(
    image: np.ndarray, kernel_size: int, stride: int | None = None
) -> np.ndarray:
    """The largest value of each window, for each map by itself. image: (C, H, W).

    Without a stride, the windows lie side by side.
    """
    ...
