import numpy as np


def dilated_conv2d(
    image: np.ndarray, kernel: np.ndarray, dilation: int = 1
) -> np.ndarray:
    """The convolution of a map, (H, W), with a filter, (kH, kW),
    whose weights are `dilation` pixels apart."""
    down, right = (dilation * (k - 1) for k in kernel.shape)
    out = np.empty((image.shape[0] - down, image.shape[1] - right))
    for i, j in np.ndindex(out.shape):
        window = image[i : i + down + 1 : dilation, j : j + right + 1 : dilation]
        out[i, j] = (window * kernel).sum()
    return out


def receptive_field(
    kernels: list[int], strides: list[int], dilations: list[int]
) -> int:
    """From how many pixels side by side one number after these layers is computed,
    gaps included."""
    field, step = 1, 1
    for k, s, r in zip(kernels, strides, dilations):
        field += r * (k - 1) * step
        step *= s
    return field
