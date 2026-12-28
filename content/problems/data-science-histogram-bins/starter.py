import numpy as np


def box_width(x: np.ndarray) -> float:
    """The width for the boxes of a histogram of x, (N,),
    after Freedman and Diaconis."""
    ...


def histogram(x: np.ndarray, width: float) -> tuple[np.ndarray, np.ndarray]:
    """The edges, (K + 1,), at whole multiples of the width,
    and how many values are in each box, (K,)."""
    ...
