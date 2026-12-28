import numpy as np


def flatten(x: np.ndarray, start_dim: int = 0) -> np.ndarray:
    """x with all axes from start_dim on joined into one,
    the last axis running fastest."""
    ...


def pixel_of(index: int, shape: tuple[int, int, int]) -> tuple[int, int, int]:
    """The (channel, row, column) that stands at this position when an image
    of shape (C, H, W) is flattened."""
    ...
