import numpy as np


def ppo_loss(
    logp_new: np.ndarray, logp_old: np.ndarray, advantage: np.ndarray, eps: float = 0.2
) -> float:
    """The clipped loss for n answers: their log-probabilities now and when they were
    written, and their advantages."""
    ...


def ppo_gradient(
    logp_new: np.ndarray, logp_old: np.ndarray, advantage: np.ndarray, eps: float = 0.2
) -> np.ndarray:
    """The derivative of the loss with respect to each entry of logp_new, (n,)."""
    ...
