import numpy as np


def count(layers: list[tuple], shape: tuple[int, int, int]) -> list[tuple[int, int]]:
    """The number of weights and of multiplications of each layer,
    for a picture of this shape, (C, H, W)."""
    C, H, W = shape
    counts = []
    for kind, *sizes in layers:
        weights = multiplications = 0
        if kind == "pool":
            H, W = H // 2, W // 2
        elif kind == "conv":
            C_out, k = sizes
            weights, multiplications = (
                (C * k * k + 1) * C_out,
                C * k * k * C_out * H * W,
            )
            C = C_out
        else:
            n_in, n_out = C * H * W, sizes[0]
            weights, multiplications = (n_in + 1) * n_out, n_in * n_out
            C, H, W = n_out, 1, 1
        counts.append((weights, multiplications))
    return counts


# Ready to use:

VGG16 = [
    *[("conv", 64, 3)] * 2,
    ("pool",),
    *[("conv", 128, 3)] * 2,
    ("pool",),
    *[("conv", 256, 3)] * 3,
    ("pool",),
    *[("conv", 512, 3)] * 3,
    ("pool",),
    *[("conv", 512, 3)] * 3,
    ("pool",),
    *[("linear", 4096)] * 2,
    ("linear", 1000),
]
