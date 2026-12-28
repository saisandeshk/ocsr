import numpy as np


def adafactor_step(
    w: np.ndarray, g: np.ndarray, row: np.ndarray, col: np.ndarray, t: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Step t (1 for the first) for one matrix:
    the new weights (n, m) and the new means (n,) and (m,).

    w, g: (n, m). row: (n,) and col: (m,), the means of the squared gradients so far.
    """
    ...


def stored(shapes: list[tuple[int, ...]]) -> tuple[int, int]:
    """How many numbers Adam and Adafactor keep for the squared gradients of arrays
    with one or two axes."""
    ...
