import numpy as np


def reward_model_nll(
    y: np.ndarray, r_a: np.ndarray, r_b: np.ndarray, noise: float = 0.0
) -> np.ndarray:
    """The loss of a vote: y is 1 for a, 0 for b and 1/2 for a draw.

    noise: the share of votes that are a coin toss.
    """
    ...


def reward_model_nll_gradient(
    y: np.ndarray, r_a: np.ndarray, r_b: np.ndarray, noise: float = 0.0
) -> np.ndarray:
    """The derivative of the loss with respect to r_a."""
    ...
