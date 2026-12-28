import numpy as np


def hard_sigmoid(x: np.ndarray, width: float = 2.5) -> np.ndarray:
    """A line from 0 at -width to 1 at width, and flat beyond.

    The result has the shape of x.
    """
    ...


def largest_gap(width: float = 2.5) -> float:
    """The largest distance between hard_sigmoid with this width and the sigmoid,
    over all inputs."""
    ...
