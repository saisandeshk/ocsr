import numpy as np


def instance_norm(
    x: np.ndarray, gamma: np.ndarray, beta: np.ndarray, eps: float = 1e-5
) -> np.ndarray:
    """Every channel of every image with mean 0 and variance 1, then scaled and shifted.

    x: (N, C, ...). gamma, beta: (C,) or (N, C). The result has the shape of x.
    Raises a ValueError when the last length of gamma or beta is not C.
    """
    if gamma.shape[-1] != x.shape[1] or beta.shape[-1] != x.shape[1]:
        raise ValueError(
            f"gamma and beta need {x.shape[1]} channels, "
            f"and have {gamma.shape[-1]} and {beta.shape[-1]}"
        )
    positions = tuple(range(2, x.ndim))
    mean = x.mean(axis=positions, keepdims=True)
    var = x.var(axis=positions, keepdims=True)
    gamma, beta = (
        np.expand_dims(a, tuple(range(a.ndim, a.ndim + len(positions))))
        for a in (gamma, beta)
    )
    return gamma * (x - mean) / np.sqrt(var + eps) + beta


def adain(content: np.ndarray, style: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    """content, with the mean and the deviation of the style image in every channel.

    content: (N, C, ...). style: (N, C, ...), perhaps of another size.
    The result has the shape of content.
    """
    positions = tuple(range(2, style.ndim))
    return instance_norm(
        content,
        np.sqrt(style.var(axis=positions) + eps),
        style.mean(axis=positions),
        eps,
    )
