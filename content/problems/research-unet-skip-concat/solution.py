import numpy as np


def center_crop(x: np.ndarray, H: int, W: int) -> np.ndarray:
    """The middle of the maps x, (C, h, w), with the size (C, H, W)."""
    top, left = (x.shape[1] - H) // 2, (x.shape[2] - W) // 2
    return x[:, top : top + H, left : left + W]


def up_step(below: np.ndarray, bridge: np.ndarray) -> np.ndarray:
    """The cropped bridge, (C_2, H, W), and behind it `below`, (C_1, h, w),
    twice as large: (C_2 + C_1, 2h, 2w)."""
    larger = below.repeat(2, axis=1).repeat(2, axis=2)
    return np.concatenate([center_crop(bridge, *larger.shape[1:]), larger])


def output_size(n: int, depth: int) -> int:
    """The side of the answer for a picture with the side n,
    if no convolution has a frame."""
    for _ in range(depth):
        n -= 4
        if n % 2 or n <= 0:
            raise ValueError(f"a map of {n} by {n} pixels cannot be halved")
        n //= 2
    n -= 4
    if n <= 0:
        raise ValueError("nothing is left at the bottom")
    for _ in range(depth):
        n = 2 * n - 4
        if n <= 0:
            raise ValueError("nothing is left on the way up")
    return n
