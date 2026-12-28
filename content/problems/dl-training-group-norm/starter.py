import numpy as np


def group_norm(
    x: np.ndarray,
    num_groups: int,
    gamma: np.ndarray,
    beta: np.ndarray,
    eps: float = 1e-5,
) -> np.ndarray:
    """Every group of channels of every image with mean 0 and variance 1,
    then scaled and shifted by channel.

    x: (N, C, ...). gamma, beta: (C,). The result has the shape of x.
    Raises a ValueError when num_groups does not divide C,
    or gamma or beta has another shape.
    """
    ...
