import numpy as np


def center_crop(x: np.ndarray, H: int, W: int) -> np.ndarray:
    """The middle of the maps x, (C, h, w), with the size (C, H, W)."""
    ...


def up_step(below: np.ndarray, bridge: np.ndarray) -> np.ndarray:
    """The cropped bridge, (C_2, H, W), and behind it `below`, (C_1, h, w),
    twice as large: (C_2 + C_1, 2h, 2w)."""
    ...


def output_size(n: int, depth: int) -> int:
    """The side of the answer for a picture with the side n,
    if no convolution has a frame."""
    ...
