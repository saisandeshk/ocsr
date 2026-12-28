import numpy as np


def group_advantages(rewards: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """How much better each answer is than its siblings, in units of their spread.

    (P, G), a question in each row.
    """
    centered = rewards - rewards.mean(axis=1, keepdims=True)
    return centered / (rewards.std(axis=1, keepdims=True) + eps)


def clipped_surrogate_loss(
    ratio: np.ndarray, advantage: np.ndarray, clip_eps: float
) -> float:
    """Minus the gain of a step, seen pessimistically.

    ratio: new probability / old one, same shape as advantage.
    """
    clipped = np.clip(ratio, 1 - clip_eps, 1 + clip_eps)
    return float(-np.minimum(ratio * advantage, clipped * advantage).mean())


def grpo_loss(
    logp_new: np.ndarray, logp_old: np.ndarray, rewards: np.ndarray, clip_eps: float
) -> float:
    """The clipped loss for answers with these log-probabilities and points.

    All (P, G).
    """
    return clipped_surrogate_loss(
        np.exp(logp_new - logp_old), group_advantages(rewards), clip_eps
    )
