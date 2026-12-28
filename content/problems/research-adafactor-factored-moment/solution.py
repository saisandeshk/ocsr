import math

import numpy as np


def rms(x: np.ndarray) -> float:
    """The root of the mean of the squares."""
    return math.sqrt(np.mean(x**2))


def adafactor_step(
    w: np.ndarray, g: np.ndarray, row: np.ndarray, col: np.ndarray, t: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Step t (1 for the first) for one matrix:
    the new weights (n, m) and the new means (n,) and (m,).

    w, g: (n, m). row: (n,) and col: (m,), the means of the squared gradients so far.
    """
    square, beta = g**2 + 1e-30, 1 - t**-0.8
    row = beta * row + (1 - beta) * square.mean(axis=1)
    col = beta * col + (1 - beta) * square.mean(axis=0)
    u = g / np.sqrt(np.outer(row, col) / row.mean())
    u = u / max(1.0, rms(u))
    rate = min(0.01, 1 / math.sqrt(t)) * max(0.001, rms(w))
    return w - rate * u, row, col


def stored(shapes: list[tuple[int, ...]]) -> tuple[int, int]:
    """How many numbers Adam and Adafactor keep for the squared gradients of arrays
    with one or two axes."""
    return sum(math.prod(shape) for shape in shapes), sum(
        sum(shape) for shape in shapes
    )
