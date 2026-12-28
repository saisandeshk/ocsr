import numpy as np


def count(layers: list[tuple], shape: tuple[int, int, int]) -> list[tuple[int, int]]:
    """The number of weights and of multiplications of each layer,
    for a picture of this shape, (C, H, W)."""
    ...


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
