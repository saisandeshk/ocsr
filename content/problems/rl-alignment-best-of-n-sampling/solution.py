import numpy as np


def best_of_n(probs: np.ndarray, rewards: np.ndarray, n: int) -> np.ndarray:
    """The probability (K,) of each answer to have the highest reward among n
    that are drawn.

    probs, rewards: (K,). Of equally good ones, the first that was drawn is taken.
    """
    below = (rewards[:, None] > rewards) @ probs
    equal = (rewards[:, None] == rewards) @ probs
    return probs / equal * ((below + equal) ** n - below**n)


def gain_and_cost(
    probs: np.ndarray, rewards: np.ndarray, n: int
) -> tuple[float, float]:
    """By how much best of n raises the expected reward,
    and its KL divergence from the model."""
    new = best_of_n(probs, rewards, n)
    shown = new > 0
    cost = np.sum(new[shown] * np.log(new[shown] / probs[shown]))
    return float((new - probs) @ rewards), float(cost)
