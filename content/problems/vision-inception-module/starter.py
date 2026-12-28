import numpy as np

from _load import load_solution

conv2d_im2col = load_solution("vision-conv-im2col").conv2d_im2col


def same_conv(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """ReLU of the filters, (C_out, C_in, k, k), on x, (C_in, H, W),
    with a frame of zeros: (C_out, H, W)."""
    ...


def inception(x: np.ndarray, kernels: dict[str, np.ndarray]) -> np.ndarray:
    """The maps of all four branches for x, (C, H, W),
    one behind the other: (sum of the filters, H, W)."""
    ...


def weights(shapes: dict[str, tuple[int, int, int, int]]) -> int:
    """The number of weights and biases of filters with these
    shapes, (C_out, C_in, k, k)."""
    ...
