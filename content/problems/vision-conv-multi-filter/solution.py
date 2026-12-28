import numpy as np

from _load import load_solution

conv2d_multi_channel = load_solution("vision-conv-multi-channel").conv2d_multi_channel


def conv2d_multi_filter(image: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """A map for each filter. image: (C_in, H, W). kernel: (C_out, C_in, kH, kW).

    Returns (C_out, H - kH + 1, W - kW + 1).
    """
    return np.stack([conv2d_multi_channel(image, one) for one in kernel])
