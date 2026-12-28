import numpy as np


def ppo_loss(
    logp_new: np.ndarray, logp_old: np.ndarray, advantage: np.ndarray, eps: float = 0.2
) -> float:
    """The clipped loss for n answers: their log-probabilities now and when they were
    written, and their advantages."""
    ratio = np.exp(logp_new - logp_old)
    return float(
        -np.mean(
            np.minimum(ratio * advantage, np.clip(ratio, 1 - eps, 1 + eps) * advantage)
        )
    )


def ppo_gradient(
    logp_new: np.ndarray, logp_old: np.ndarray, advantage: np.ndarray, eps: float = 0.2
) -> np.ndarray:
    """The derivative of the loss with respect to each entry of logp_new, (n,)."""
    ratio = np.exp(logp_new - logp_old)
    far_enough = np.where(advantage > 0, ratio > 1 + eps, ratio < 1 - eps)
    return np.where(far_enough, 0.0, -ratio * advantage / len(ratio))
