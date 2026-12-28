import numpy as np

from _load import load_solution

conv2d_multi_filter = load_solution("vision-conv-multi-filter").conv2d_multi_filter
relu_forward = load_solution("dl-activation-relu").relu_forward


def dense_block(x: np.ndarray, kernels: list[np.ndarray]) -> np.ndarray:
    """All maps of a block, (C_0 + g_0 + g_1 + ..., H, W): those of x, (C_0, H, W),
    and those of each layer."""
    for kernel in kernels:
        framed = np.pad(x, ((0, 0), (1, 1), (1, 1)))
        x = np.concatenate([x, relu_forward(conv2d_multi_filter(framed, kernel))])
    return x


def weights(C_0: int, g: int, layers: int) -> int:
    """The number of weights in the 3 by 3 filters of a block
    in which each layer adds g maps."""
    return sum(9 * (C_0 + l * g) * g for l in range(layers))
