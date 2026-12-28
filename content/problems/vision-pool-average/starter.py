import numpy as np


def avg_pool2d(
    image: np.ndarray, kernel_size: int, stride: int | None = None
) -> np.ndarray:
    """The mean of each window, for each map by itself.

    image: (C, H, W). Returns (C, H', W').
    """
    ...


def avg_pool2d_backward(
    grad_output: np.ndarray,
    shape: tuple[int, int, int],
    kernel_size: int,
    stride: int | None = None,
) -> np.ndarray:
    """The gradient for an image of the given shape, (C, H, W),
    from that for the means, (C, H', W')."""
    ...
