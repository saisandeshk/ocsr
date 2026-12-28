import numpy as np


def label_components(mask: np.ndarray, neighbors: int = 4) -> tuple[np.ndarray, int]:
    """The number of its thing for each pixel, (H, W), 0 for the background,
    and how many things there are."""
    ...


def measure(
    labels: np.ndarray, count: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The area, (count,), the center, (count, 2), and the box, (count, 4),
    of each thing."""
    ...
