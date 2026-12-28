import numpy as np


def gae(
    rewards: np.ndarray, values: np.ndarray, last_value: float, gamma: float, lam: float
) -> tuple[np.ndarray, np.ndarray]:
    """The advantage of each token, and what the value model should have predicted
    there, both (T,).

    values[t]: the reward that was expected before token t.
    last_value: the one after the last token.
    """
    surprises = rewards + gamma * np.append(values[1:], last_value) - values
    advantages = np.empty(len(surprises))
    later = 0.0
    for t in reversed(range(len(surprises))):
        later = surprises[t] + gamma * lam * later
        advantages[t] = later
    return advantages, advantages + values
