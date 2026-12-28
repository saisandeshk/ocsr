import numpy as np


def dilated_conv2d(
    image: np.ndarray, kernel: np.ndarray, dilation: int = 1
) -> np.ndarray:
    """The convolution of a map, (H, W), with a filter, (kH, kW),
    whose weights are `dilation` pixels apart."""
    ...


def receptive_field(
    kernels: list[int], strides: list[int], dilations: list[int]
) -> int:
    """From how many pixels side by side one number after these layers is computed,
    gaps included."""
    ...
