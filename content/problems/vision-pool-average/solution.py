import numpy as np


def avg_pool2d(
    image: np.ndarray, kernel_size: int, stride: int | None = None
) -> np.ndarray:
    """The mean of each window, for each map by itself.

    image: (C, H, W). Returns (C, H', W').
    """
    stride = kernel_size if stride is None else stride
    C, H, W = image.shape
    out = np.empty(
        (C, (H - kernel_size) // stride + 1, (W - kernel_size) // stride + 1)
    )
    for i, j in np.ndindex(out.shape[1:]):
        top, left = i * stride, j * stride
        out[:, i, j] = image[
            :, top : top + kernel_size, left : left + kernel_size
        ].mean(axis=(1, 2))
    return out


def avg_pool2d_backward(
    grad_output: np.ndarray,
    shape: tuple[int, int, int],
    kernel_size: int,
    stride: int | None = None,
) -> np.ndarray:
    """The gradient for an image of the given shape, (C, H, W),
    from that for the means, (C, H', W')."""
    stride = kernel_size if stride is None else stride
    grad = np.zeros(shape)
    for i, j in np.ndindex(grad_output.shape[1:]):
        top, left = i * stride, j * stride
        share = grad_output[:, i, j, None, None] / kernel_size**2
        grad[:, top : top + kernel_size, left : left + kernel_size] += share
    return grad
