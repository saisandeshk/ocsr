import numpy as np


def advantages(rewards: np.ndarray) -> np.ndarray:
    """How much better each of the G answers is than the others are on average, (G,)."""
    ...


def policy_gradient_loss(
    logprobs: np.ndarray, written: np.ndarray, rewards: np.ndarray
) -> float:
    """The loss whose gradient makes answers that beat the others more likely.

    logprobs: (G, T), one for each token.
    written: (G, T), True where the model wrote the token. rewards: (G,).
    """
    ...
