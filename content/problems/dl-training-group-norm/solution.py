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
    n, c = x.shape[:2]
    if c % num_groups:
        raise ValueError(f"{c} channels do not divide into {num_groups} groups")
    if gamma.shape != (c,) or beta.shape != (c,):
        raise ValueError(
            f"gamma and beta need the shape ({c},), not {gamma.shape} and {beta.shape}"
        )

    groups = x.reshape(n, num_groups, -1)
    mean = groups.mean(axis=-1, keepdims=True)
    var = groups.var(axis=-1, keepdims=True)
    normal = ((groups - mean) / np.sqrt(var + eps)).reshape(x.shape)

    by_channel = (c,) + (1,) * (x.ndim - 2)  # lines up with axis 1
    return gamma.reshape(by_channel) * normal + beta.reshape(by_channel)
