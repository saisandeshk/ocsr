import math

import numpy as np


def returns(rewards: np.ndarray, gamma: float) -> np.ndarray:
    """What each step is worth: its reward and all later ones, each discounted, (T,)."""
    ...


def forever(reward: float, gamma: float) -> float:
    """What this reward in every step is worth, without an end."""
    ...


def horizon(gamma: float, share: float = 0.5) -> int:
    """The first number of steps after which a reward counts less than this share."""
    ...
