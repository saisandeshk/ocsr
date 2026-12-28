import numpy as np

from _load import load_solution

cnn_block = load_solution("vision-cnn-one-block").cnn_block


def stack_cnn_blocks(
    image: np.ndarray, kernels: list[np.ndarray], pool_size: int = 2
) -> np.ndarray:
    """The image (C, H, W) after one block for each kernel (F, C, k, k),
    where C is the F of the one before."""
    x = image
    for kernel in kernels:
        x = cnn_block(x, kernel, pool_size)
    return x


def receptive_field(kernel_sizes: list[int], pool_size: int = 2) -> int:
    """How many pixels side by side one number behind these blocks depends on."""
    field = 1
    for size in reversed(kernel_sizes):  # from the last number back to the image
        field = field * pool_size + size - 1
    return field
