import numpy as np


def hard_sigmoid(x: np.ndarray, width: float = 2.5) -> np.ndarray:
    """A line from 0 at -width to 1 at width, and flat beyond.

    The result has the shape of x.
    """
    return np.clip(x / (2 * width) + 0.5, 0, 1)


def largest_gap(width: float = 2.5) -> float:
    """The largest distance between hard_sigmoid with this width and the sigmoid,
    over all inputs."""
    x = np.linspace(
        -width, width, 10_001
    )  # beyond the ends the line stands still and the sigmoid comes closer
    return float(np.abs(hard_sigmoid(x, width) - 1 / (1 + np.exp(-x))).max())
