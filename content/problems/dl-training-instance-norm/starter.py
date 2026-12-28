import numpy as np


def instance_norm(
    x: np.ndarray, gamma: np.ndarray, beta: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """Every channel of every image with mean 0 and variance 1, then scaled and shifted.

    x: (N, C, ...). gamma, beta: (C,) or (N, C). The result has the shape of x.
    Raises a ValueError when the last length of gamma or beta is not C.
    """
    ...


def adain(content: np.ndarray, style: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    """content, with the mean and the deviation of the style image in every channel.

    content: (N, C, ...). style: (N, C, ...), perhaps of another size.
    The result has the shape of content.
    """
    ...
