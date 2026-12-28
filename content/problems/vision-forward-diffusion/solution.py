import numpy as np


def step_by_step(x0: np.ndarray, betas: np.ndarray, noises: np.ndarray) -> np.ndarray:
    """The picture x0, (...), after one small step for each of the betas, (T,),
    with the noises (T, ...)."""
    x = x0
    for beta, noise in zip(betas, noises):
        x = np.sqrt(1 - beta) * x + np.sqrt(beta) * noise
    return x


def q_sample(
    x0: np.ndarray, t: np.ndarray, alpha_bars: np.ndarray, noise: np.ndarray
) -> np.ndarray:
    """Each picture of the batch x0, (N, ...), after the steps 0 to t[i], in one jump.

    noise has the shape of x0.
    """
    left = alpha_bars[t].reshape(-1, *[1] * (x0.ndim - 1))
    return np.sqrt(left) * x0 + np.sqrt(1 - left) * noise
