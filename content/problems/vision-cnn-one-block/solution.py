import numpy as np

from _load import load_solution

conv2d_multi_filter = load_solution("vision-conv-multi-filter").conv2d_multi_filter
relu_forward = load_solution("dl-activation-relu").relu_forward
max_pool2d = load_solution("vision-pool-max").max_pool2d


def cnn_block(image: np.ndarray, kernel: np.ndarray, pool_size: int = 2) -> np.ndarray:
    """Convolution, ReLU and max pooling.

    image: (C, H, W). kernel: (F, C, kH, kW). The result: (F, H', W').
    """
    return max_pool2d(relu_forward(conv2d_multi_filter(image, kernel)), pool_size)


def block_shape(
    image_shape: tuple[int, int, int],
    kernel_shape: tuple[int, int, int, int],
    pool_size: int = 2,
) -> tuple[int, int, int]:
    """The shape (F, H', W') that cnn_block returns for these shapes.

    Raises a ValueError when the channels differ,
    or when nothing is left in height or width.
    """
    channels, height, width = image_shape
    filters, kernel_channels, kernel_h, kernel_w = kernel_shape
    if kernel_channels != channels:
        raise ValueError(
            f"the image has {channels} channels, "
            f"and the filters are made for {kernel_channels}"
        )
    out_h = (height - kernel_h + 1) // pool_size
    out_w = (width - kernel_w + 1) // pool_size
    if out_h < 1 or out_w < 1:
        raise ValueError(f"nothing is left of an image of {height} x {width}")
    return filters, out_h, out_w
