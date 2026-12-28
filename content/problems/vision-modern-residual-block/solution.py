import numpy as np

from _load import load_solution

conv2d_multi_filter = load_solution("vision-conv-multi-filter").conv2d_multi_filter
relu_forward = load_solution("dl-activation-relu").relu_forward


def residual_block(x: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    """ReLU of x plus its convolution with a frame of zeros.

    x: (C, H, W). kernel: (C, C, 3, 3). Returns (C, H, W).
    """
    framed = np.pad(x, ((0, 0), (1, 1), (1, 1)))
    return relu_forward(x + conv2d_multi_filter(framed, kernel))
