import numpy as np

from _load import load_solution

conv2d_im2col = load_solution("vision-conv-im2col").conv2d_im2col


def same_conv(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """ReLU of the filters, (C_out, C_in, k, k), on x, (C_in, H, W),
    with a frame of zeros: (C_out, H, W)."""
    frame = kernel.shape[-1] // 2
    return np.maximum(
        conv2d_im2col(np.pad(x, ((0, 0), (frame, frame), (frame, frame))), kernel), 0
    )


def inception(x: np.ndarray, kernels: dict[str, np.ndarray]) -> np.ndarray:
    """The maps of all four branches for x, (C, H, W),
    one behind the other: (sum of the filters, H, W)."""
    framed = np.pad(x, ((0, 0), (1, 1), (1, 1)), constant_values=-np.inf)
    largest = np.lib.stride_tricks.sliding_window_view(framed, (3, 3), axis=(1, 2)).max(
        axis=(3, 4)
    )
    return np.concatenate(
        [
            same_conv(x, kernels["one"]),
            same_conv(same_conv(x, kernels["reduce3"]), kernels["three"]),
            same_conv(same_conv(x, kernels["reduce5"]), kernels["five"]),
            same_conv(largest, kernels["pool"]),
        ]
    )


def weights(shapes: dict[str, tuple[int, int, int, int]]) -> int:
    """The number of weights and biases of filters with these
    shapes, (C_out, C_in, k, k)."""
    return sum(out * (into * k * k + 1) for out, into, k, _ in shapes.values())
