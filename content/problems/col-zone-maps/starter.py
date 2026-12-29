import numpy as np


def zones(column: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """The smallest and the largest value of each block of `size` rows."""
    ...


def z_order(x: np.ndarray, y: np.ndarray, bits: int) -> np.ndarray:
    """One number per row, with the bits of x and y in turns."""
    ...


def to_read(
    maps: dict[str, tuple[np.ndarray, np.ndarray]], question: dict[str, tuple[int, int]]
) -> np.ndarray:
    """The numbers of the blocks that may contain a row for the question."""
    ...
