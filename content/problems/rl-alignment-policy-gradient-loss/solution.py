import numpy as np


def advantages(rewards: np.ndarray) -> np.ndarray:
    """How much better each of the G answers is than the others are on average, (G,)."""
    others = (np.sum(rewards) - rewards) / (len(rewards) - 1)
    return rewards - others


def policy_gradient_loss(
    logprobs: np.ndarray, written: np.ndarray, rewards: np.ndarray
) -> float:
    """The loss whose gradient makes answers that beat the others more likely.

    logprobs: (G, T), one for each token.
    written: (G, T), True where the model wrote the token. rewards: (G,).
    """
    answers = np.where(written, logprobs, 0.0).sum(axis=1)
    return float(-np.mean(advantages(rewards) * answers))
