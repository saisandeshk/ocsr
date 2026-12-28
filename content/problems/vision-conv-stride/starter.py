import numpy as np


def conv2d_with_stride(
    image: np.ndarray, kernel: np.ndarray, stride: int = 1
) -> np.ndarray:
    """The filter at every stride-th place, down and to the right.

    image: (H, W). kernel: (kH, kW).
    """
    ...
