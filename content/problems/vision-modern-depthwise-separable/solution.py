import numpy as np

from _load import load_solution

conv2d_single_filter = load_solution("vision-conv-single-filter").conv2d_single_filter
pointwise_conv = load_solution("vision-modern-pointwise-conv").pointwise_conv


def depthwise_separable_conv2d(
    x: np.ndarray, depthwise_kernel: np.ndarray, pointwise_kernel: np.ndarray
) -> np.ndarray:
    """A filter for each map, and then a mix of the maps at each pixel.
    Returns (C_out, H - kH + 1, W - kW + 1).

    x: (C_in, H, W). depthwise_kernel: (C_in, 1, kH, kW).
    pointwise_kernel: (C_out, C_in, 1, 1).
    """
    seen = np.stack(
        [
            conv2d_single_filter(one, kernel[0])
            for one, kernel in zip(x, depthwise_kernel, strict=True)
        ]
    )
    return pointwise_conv(seen, pointwise_kernel)
