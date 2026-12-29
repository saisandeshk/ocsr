import numpy as np


def zones(column: np.ndarray, size: int) -> tuple[np.ndarray, np.ndarray]:
    """The smallest and the largest value of each block of `size` rows."""
    starts = np.arange(0, len(column), size)
    return np.minimum.reduceat(column, starts), np.maximum.reduceat(column, starts)


def z_order(x: np.ndarray, y: np.ndarray, bits: int) -> np.ndarray:
    """One number per row, with the bits of x and y in turns."""
    code = np.zeros(len(x), np.int64)
    for i in range(bits):
        code |= (x.astype(np.int64) >> i & 1) << 2 * i
        code |= (y.astype(np.int64) >> i & 1) << 2 * i + 1
    return code


def to_read(
    maps: dict[str, tuple[np.ndarray, np.ndarray]], question: dict[str, tuple[int, int]]
) -> np.ndarray:
    """The numbers of the blocks that may contain a row for the question."""
    needed = np.ones(len(next(iter(maps.values()))[0]), bool)
    for name, (low, high) in question.items():
        smallest, largest = maps[name]
        needed &= (smallest <= high) & (low <= largest)
    return np.flatnonzero(needed)
