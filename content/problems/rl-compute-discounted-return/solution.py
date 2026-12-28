import math

import numpy as np


def returns(rewards: np.ndarray, gamma: float) -> np.ndarray:
    """What each step is worth: its reward and all later ones, each discounted, (T,)."""
    result, later = np.empty(len(rewards)), 0.0
    for t in reversed(range(len(rewards))):
        later = rewards[t] + gamma * later
        result[t] = later
    return result


def forever(reward: float, gamma: float) -> float:
    """What this reward in every step is worth, without an end."""
    return reward / (1 - gamma)


def horizon(gamma: float, share: float = 0.5) -> int:
    """The first number of steps after which a reward counts less than this share."""
    steps = max(0, math.floor(math.log(share) / math.log(gamma)) - 1)
    while gamma**steps >= share:
        steps += 1
    return steps
