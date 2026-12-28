import numpy as np


def conv2d_im2col(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """Every filter at every place, as one matrix product. image: (C_in, H, W).
    kernel: (C_out, C_in, kH, kW).

    Returns (C_out, H - kH + 1, W - kW + 1).
    """
    filters, _, kH, kW = kernel.shape
    windows = np.lib.stride_tricks.sliding_window_view(image, (kH, kW), axis=(1, 2))
    _, rows, columns, _, _ = windows.shape
    patches = windows.transpose(1, 2, 0, 3, 4).reshape(
        rows * columns, -1
    )  # one patch in each row
    maps = patches @ kernel.reshape(filters, -1).T  # (places, filters)
    return maps.T.reshape(filters, rows, columns)
