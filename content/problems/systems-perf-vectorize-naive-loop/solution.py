import numpy as np


def runs(values: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Where each run of equal numbers begins, how long it is, and which number it is.

    values: (N,).
    """
    borders = np.flatnonzero(values[1:] != values[:-1]) + 1
    starts = np.concatenate([[0], borders]) if len(values) else borders
    return starts, np.diff(starts, append=len(values)), values[starts]
